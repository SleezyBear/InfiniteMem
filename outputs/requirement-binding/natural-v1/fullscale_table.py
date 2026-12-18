"""Print full-scale scores side by side: fullscale_table.py TAG ckpt1 [ckpt2 ...]."""
import json, subprocess, sys
tag, checkpoints = sys.argv[1], sys.argv[2:]
cols = [("n", "requests"), ("exact", "exact_delivered"), ("compl", "complete_delivered"),
        ("routable", "routable"), ("exR", "exact_routable"), ("cmpC", "compression_complete"),
        ("cmpX", "compression_exact"), ("gain", "gains"), ("loss", "losses"),
        ("rtMiss", "routing_missing_originals"), ("rejOrig", "rejected_available_originals"),
        ("otherV", "other_conversation_verified_out_of_scope"),
        ("otherU", "other_conversation_unverified"), ("sameSur", "same_conversation_surplus"),
        ("mSup", "missing_support"), ("pack", "lost_in_packing"), ("capF", "capacity_failures")]
for ckpt in checkpoints:
    out = subprocess.run([sys.executable, "-X", "utf8", "-B", "-m",
                          "research.context_development.requirement_binding_fullscale", "score",
                          "--checkpoint", ckpt, "--tag", tag] + (["--boards", "xconv-dev"] if tag.startswith("xdev") else []),
                         capture_output=True, text=True, check=True).stdout
    scores = json.loads(out)
    print(ckpt)
    print(f"{'board|arm':30s}" + "".join(f"{c:>8s}" for c, _ in cols))
    for k, v in scores.items():
        print(f"{k:30s}" + "".join(f"{v.get(f, 0):>8}" for _, f in cols))
