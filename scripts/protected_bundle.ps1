# Portable encryption for the protected Set B bundle (AES-256-CBC + HMAC-SHA256, .NET only).
# Encrypted file layout: IV (16 bytes) || ciphertext || HMAC-SHA256(IV || ciphertext) (32 bytes).
# Key file: one line of 128 hex characters = AES key (32 bytes) || HMAC key (32 bytes).
# The key file must never be committed. OpenSSL equivalent for the AES part:
#   openssl enc -d -aes-256-cbc -K <first 64 hex> -iv <IV hex> -in <ciphertext only>
#
# usage: protected_bundle.ps1 encrypt PLAIN.json OUT.bin KEYFILE   (creates KEYFILE if absent)
#        protected_bundle.ps1 decrypt IN.bin OUT.json KEYFILE
param([string]$Command, [string]$Source, [string]$Target, [string]$KeyFile)
$ErrorActionPreference = "Stop"

function Read-Key([string]$path) {
    $hex = (Get-Content -LiteralPath $path -Raw).Trim()
    if ($hex.Length -ne 128) { throw "Key file must hold 128 hex characters." }
    $bytes = New-Object byte[] 64
    for ($i = 0; $i -lt 64; $i++) { $bytes[$i] = [Convert]::ToByte($hex.Substring(2 * $i, 2), 16) }
    return ,$bytes
}

function Split-Bytes([byte[]]$data, [int]$offset, [int]$count) {
    $part = New-Object byte[] $count
    [Array]::Copy($data, $offset, $part, 0, $count)
    return ,$part
}

if ($Command -eq "encrypt") {
    if (-not (Test-Path -LiteralPath $KeyFile)) {
        $fresh = New-Object byte[] 64
        [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($fresh)
        [System.IO.File]::WriteAllText($KeyFile, (($fresh | ForEach-Object { $_.ToString("x2") }) -join ""))
    }
    $key = Read-Key $KeyFile
    $aes = [System.Security.Cryptography.Aes]::Create()
    $aes.Mode = "CBC"; $aes.Padding = "PKCS7"
    $aes.Key = Split-Bytes $key 0 32; $aes.GenerateIV()
    $plain = [System.IO.File]::ReadAllBytes($Source)
    $cipher = $aes.CreateEncryptor().TransformFinalBlock($plain, 0, $plain.Length)
    $body = New-Object byte[] (16 + $cipher.Length)
    [Array]::Copy($aes.IV, 0, $body, 0, 16)
    [Array]::Copy($cipher, 0, $body, 16, $cipher.Length)
    $hmac = New-Object System.Security.Cryptography.HMACSHA256 (, (Split-Bytes $key 32 32))
    $mac = $hmac.ComputeHash($body)
    $out = [System.IO.File]::Create($Target)
    $out.Write($body, 0, $body.Length); $out.Write($mac, 0, 32); $out.Close()
    "encrypted $($plain.Length) bytes"
}
elseif ($Command -eq "decrypt") {
    $key = Read-Key $KeyFile
    $all = [System.IO.File]::ReadAllBytes($Source)
    $body = Split-Bytes $all 0 ($all.Length - 32)
    $mac = Split-Bytes $all ($all.Length - 32) 32
    $hmac = New-Object System.Security.Cryptography.HMACSHA256 (, (Split-Bytes $key 32 32))
    if ([Convert]::ToBase64String($hmac.ComputeHash($body)) -ne [Convert]::ToBase64String($mac)) {
        throw "HMAC mismatch: wrong key or damaged file."
    }
    $aes = [System.Security.Cryptography.Aes]::Create()
    $aes.Mode = "CBC"; $aes.Padding = "PKCS7"
    $aes.Key = Split-Bytes $key 0 32; $aes.IV = Split-Bytes $body 0 16
    $plain = $aes.CreateDecryptor().TransformFinalBlock($body, 16, $body.Length - 16)
    [System.IO.File]::WriteAllBytes($Target, $plain)
    "decrypted $($plain.Length) bytes"
}
else { throw "usage: protected_bundle.ps1 encrypt|decrypt SOURCE TARGET KEYFILE" }
