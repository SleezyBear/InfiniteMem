# Verified e8 delivery on exposed development requests

Each section uses one live receipt per request with the same store and allowance for both systems. E/C gives exact and complete counts. The history subset includes insufficient requests. For these, completeness covers only the specified available originals. On self-contained cases the accepted set is empty and completeness by containment is vacuous. Only exactness tests correct empty delivery. Eligible means an accepted set was routed, reply closed and affordable. Omitted counts use the closest accepted set, counting supporting IDs first and other required IDs separately.

## primary characters

| Slice | N | Eligible | Raw E/C | Delivered E/C | Compression E/C | Complete + / - | Refused | Missing support / other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 364 | 359 | 150/268 | 150/235 | 0/94 | 149 / 8 | 45 | 39 / 165 |
| Eligible | 359 | 359 | 150/268 | 150/235 | 0/94 | 149 / 8 | 45 | 39 / 159 |
| History | 325 | 320 | 129/229 | 129/196 | 0/55 | 149 / 8 | 45 | 39 / 165 |
| insufficient | 64 | 64 | 41/52 | 41/48 | 0/6 | 44 / 2 | 4 | 6 / 11 |
| no_history_needed | 39 | 39 | 21/39 | 21/39 | 0/39 | 0 / 0 | 0 | 0 / 0 |
| sufficient | 261 | 256 | 88/177 | 88/148 | 0/49 | 105 / 6 | 41 | 33 / 154 |
| continuation-dev | 60 | 60 | 44/52 | 44/52 | 0/7 | 45 / 0 | 0 | 3 / 5 |
| continuation-dev2 | 60 | 60 | 45/52 | 45/52 | 0/8 | 44 / 0 | 0 | 2 / 6 |
| convomem-dev | 60 | 56 | 18/39 | 18/38 | 0/31 | 12 / 5 | 1 | 0 / 25 |
| harder | 42 | 42 | 4/23 | 4/12 | 0/8 | 5 / 1 | 17 | 0 / 49 |
| natural | 51 | 50 | 29/38 | 29/37 | 0/28 | 11 / 2 | 1 | 0 / 16 |
| new-natural | 31 | 31 | 10/22 | 10/22 | 0/12 | 10 / 0 | 1 | 5 / 9 |
| retained | 60 | 60 | 0/42 | 0/22 | 0/0 | 22 / 0 | 25 | 29 / 55 |

Volumes give messages, serialized characters and matched tokens in that order. These are marginal additions after the empty prompt, with accepted evidence counted first and verified extras second. Unknown material includes possible alternatives.

| System | Necessary | Verified extras | Undetermined | Median / p95 / max ms |
|---|---:|---:|---:|---:|
| binder | 285 / 79008 / 34129 | 58 / 16301 / 7174 | 860 / 202627 / 88996 | 10048.6 / 18595.2 / 26030.8 |
| Compression | 127 / 33050 / 14054 | 3043 / 860281 / 396141 | 4258 / 1154989 / 528585 | 1243.1 / 1758.4 / 2092.1 |

### Individual completeness losses against Compression

| Request ID | Missing supporting IDs | Other missing IDs | First visible failure |
|---|---|---|---|
| 30e452a1d96bb1575aa965562d546766ccb5b2768b285fb6d7808ea6f9c1dcae |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 055a900edcf3d3475ed64892710c64b513c22288c56f92e3723cf2dcf8ca3687 |  | t_056d1f28-9362-4689-86f4-e406d42b368b:11, t_056d1f28-9362-4689-86f4-e406d42b368b:19 | raw selection |
| source-exact:sgd:1_00038:destination_city-origin_city:insufficient |  | sgd:1_00038:2 | raw selection |
| 9b6380878664e0110c9c5f5f531e7e5f73c42728b645832f09744bf190ee3720 |  | cm_8e253d596bdc8bef:2 | raw selection |
| 147831f7ee02d9656ab423718b2fd526d14eed1ae055066ac8986f2d3d946ee4 |  | cm_19480b4f9f76f325:2 | raw selection |
| 7595168955e230cd0d4797fe0b7605e570790d52dc362cadf7296c99a42f0663 |  | cm_dca6fb4968930562:20 | raw selection |
| 1b0203cdda5f32abf2d1db69d8a8a8c3ec7411f2e2a8132eeab156dbf4ba50bc |  | cm_f256c319a5fdf440:24 | raw selection |
| c0c61dfcdd2c36e39204112b7be5b3d60c3eac875ad5afa5c41d9cf7eb52274e |  | cm_95a2be3bf94a0ed3:19 | raw selection |

## primary matched-tokens

| Slice | N | Eligible | Raw E/C | Delivered E/C | Compression E/C | Complete + / - | Refused | Missing support / other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 364 | 359 | 150/276 | 150/272 | 0/114 | 168 / 10 | 4 | 20 / 96 |
| Eligible | 359 | 359 | 150/276 | 150/272 | 0/114 | 168 / 10 | 4 | 20 / 91 |
| History | 325 | 320 | 129/237 | 129/233 | 0/75 | 168 / 10 | 4 | 20 / 96 |
| insufficient | 64 | 64 | 42/53 | 42/52 | 0/9 | 43 / 0 | 1 | 7 / 5 |
| no_history_needed | 39 | 39 | 21/39 | 21/39 | 0/39 | 0 / 0 | 0 | 0 / 0 |
| sufficient | 261 | 256 | 87/184 | 87/181 | 0/66 | 125 / 10 | 3 | 13 / 91 |
| continuation-dev | 60 | 60 | 44/53 | 44/53 | 0/9 | 44 / 0 | 0 | 3 / 4 |
| continuation-dev2 | 60 | 60 | 46/52 | 46/52 | 0/10 | 42 / 0 | 0 | 3 / 5 |
| convomem-dev | 60 | 56 | 21/40 | 21/40 | 0/33 | 11 / 4 | 0 | 0 / 23 |
| harder | 42 | 42 | 4/26 | 4/25 | 0/11 | 14 / 0 | 1 | 0 / 23 |
| natural | 51 | 50 | 25/37 | 25/37 | 0/34 | 8 / 5 | 0 | 0 / 15 |
| new-natural | 31 | 31 | 10/22 | 10/22 | 0/15 | 8 / 1 | 0 | 6 / 10 |
| retained | 60 | 60 | 0/46 | 0/43 | 0/2 | 41 / 0 | 3 | 8 / 16 |

Volumes give messages, serialized characters and matched tokens in that order. These are marginal additions after the empty prompt, with accepted evidence counted first and verified extras second. Unknown material includes possible alternatives.

| System | Necessary | Verified extras | Undetermined | Median / p95 / max ms |
|---|---:|---:|---:|---:|
| binder | 373 / 96685 / 42382 | 73 / 19116 / 8480 | 2979 / 631222 / 289690 | 10888.7 / 18837.4 / 26411.5 |
| Compression | 185 / 46718 / 20319 | 9218 / 2633062 / 1200720 | 13188 / 3658314 / 1662880 | 1409.3 / 1956.2 / 2348.6 |

### Individual completeness losses against Compression

| Request ID | Missing supporting IDs | Other missing IDs | First visible failure |
|---|---|---|---|
| 30e452a1d96bb1575aa965562d546766ccb5b2768b285fb6d7808ea6f9c1dcae |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 767ef5372f175728d5d8209b4896a490b0568b5c7464fbe4555fbb28d51c0216 |  | t_53386c44-e924-41ca-b877-a5426f646110:8 | raw selection |
| 055a900edcf3d3475ed64892710c64b513c22288c56f92e3723cf2dcf8ca3687 |  | t_056d1f28-9362-4689-86f4-e406d42b368b:11 | raw selection |
| e4ae5e9bce3f401b57bbcbf459f292e28ade1ede47151216deca03d07c823156 |  | t_037326b1-c435-4f80-8c06-88813debae6c:5 | raw selection |
| 55075f8849418c5b5200712dab936c56a433eb7489af236ee356c2cb1e220b89 |  | t_0737c5f8-dd4a-46e7-b6d5-a5e19d4c943e:6 | raw selection |
| ab0f4a935f7555adab304b5a603308b385ffe3f873eb4d27b2760a391d1a6e79 |  | t_74153fd3-0b50-4cb0-8220-8a9a00dc8861:5, t_74153fd3-0b50-4cb0-8220-8a9a00dc8861:6 | raw selection |
| 7db5a958e22fcae645a154c21baf6472e4136d6824a318f2c7402a15961ee7aa |  | cm_13367007ca2207d0:4 | raw selection |
| 9b6380878664e0110c9c5f5f531e7e5f73c42728b645832f09744bf190ee3720 |  | cm_454f8370a329dfca:2, cm_8e253d596bdc8bef:2 | raw selection |
| fb66870d969f77484cbcbdebfa72ac1201268fd6d7c417932d73f6a1c6d47d8e |  | cm_1c0763deb903e298:4 | raw selection |
| c0c61dfcdd2c36e39204112b7be5b3d60c3eac875ad5afa5c41d9cf7eb52274e |  | cm_95a2be3bf94a0ed3:19 | raw selection |

## xdev characters

| Slice | N | Eligible | Raw E/C | Delivered E/C | Compression E/C | Complete + / - | Refused | Missing support / other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 227 | 194 | 39/99 | 39/95 | 0/68 | 47 / 20 | 15 | 0 / 205 |
| Eligible | 194 | 194 | 39/99 | 39/95 | 0/68 | 47 / 20 | 13 | 0 / 153 |
| History | 227 | 194 | 39/99 | 39/95 | 0/68 | 47 / 20 | 15 | 0 / 205 |
| xdev_current_scoped | 65 | 64 | 30/41 | 30/41 | 0/21 | 23 / 3 | 2 | 0 / 31 |
| xdev_earlier_implicit | 65 | 55 | 6/31 | 6/29 | 0/23 | 12 / 6 | 7 | 0 / 50 |
| xdev_earlier_scoped | 65 | 55 | 3/23 | 3/21 | 0/24 | 8 / 11 | 4 | 0 / 59 |
| xdev_joint | 32 | 20 | 0/4 | 0/4 | 0/0 | 4 / 0 | 2 | 0 / 65 |

Volumes give messages, serialized characters and matched tokens in that order. These are marginal additions after the empty prompt, with accepted evidence counted first and verified extras second. Unknown material includes possible alternatives.

| System | Necessary | Verified extras | Undetermined | Median / p95 / max ms |
|---|---:|---:|---:|---:|
| binder | 142 / 45794 / 19920 | 57 / 18580 / 8044 | 772 / 240583 / 107163 | 11594.4 / 20525.1 / 33144.3 |
| Compression | 103 / 32261 / 14227 | 0 / 0 / 0 | 4407 / 1238254 / 577399 | 1376.0 / 1743.3 / 2110.8 |

### Individual completeness losses against Compression

| Request ID | Missing supporting IDs | Other missing IDs | First visible failure |
|---|---|---|---|
| b727f3f111c58d6b1a4db141dc20c43c43cf9f0a038c23415b44ed435fb83c2c |  | t_d6080d47-a5cc-43a6-a7de-34585da80041:11 | raw selection |
| 3640038ca3070aafc518b13156acb6ce12a397131655bae7a94cccf06f0ce268 |  | t_eb054c61-f186-4bf5-863e-5a8c5a4c241c:3 | raw selection |
| a5cb75062deb63e477c55ecaeb3759a31118a9e304b688caaca62259170f4456 |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 5e65370a426bffcca21fc3b24ffc40505d28379df036440692ff8d6d4a2e821f |  | t_e42f8070-a0ab-4703-9151-4e8c21cb6c8c:7 | raw selection |
| cfbf28a013c6f6bc3fd90b0403b5eb3fb01876bebd2c9a564e7d097ae4524ec1 |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 713183d0eb54f8c04e57fb8f58fd1a524540f0fb21c819ecf9b3473dc00bd95e |  | t_0737c5f8-dd4a-46e7-b6d5-a5e19d4c943e:6 | raw selection |
| 4c8126b97797b5b44bf8f93782235a83021eb140149245e5df1004a35f764075 |  | t_1dc1d965-7729-49a9-87ee-553a147f79c1:3 | raw selection |
| 2601e2e4f69fd0186c1231292aff38971500bc2ec02f93496578ca19608db4f1 |  | t_09f8b70e-59f3-4297-b476-7ccdbb13f410:2 | raw selection |
| b261f2c942b1ec3cead7fb3b17955c83414c2ba4b72c2d30f620def08b7d49a9 |  | t_86fe2fca-0b7e-4277-8a8a-4fc0f0591ee9:5 | raw selection |
| 17977485479e937ef01639667c0bcc72371139fb67f3e8104dbebf75a8d69a6d |  | t_4ad2ba60-b6e6-4044-9152-e51bd2cc8976:12 | raw selection |
| b733c556ca38df6379fcf0bcc3e250c1a521884dbe112e0dabf6a7db4f7a1f56 |  | t_0737c5f8-dd4a-46e7-b6d5-a5e19d4c943e:6 | refusal |
| 1ffb932de271dec6e84c2b3fd5ca6047d2b5735e2c6db91cdd7397359f56e262 |  | t_e42f8070-a0ab-4703-9151-4e8c21cb6c8c:7 | raw selection |
| e7670ae33e77031a0467ea4379d2492ce88701a5832abc87d20ddb6a2d9a8a72 |  | t_202ba475-a872-4e2b-92d3-38c69aa01772:8 | refusal |
| 48e2886d874afa26c21af2ffc712a33d4869e96c2bacb342ebfdc0c2e21cde16 |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 4e6bc25986102c7fa3b543804437c9c5c6bffdeb270d89ea234145eb8dbd7500 |  | t_86fe2fca-0b7e-4277-8a8a-4fc0f0591ee9:5 | raw selection |
| 3599ac9d4c761f36ef823d9c2a51667828836de0762b0376488617b7997cc422 |  | t_1e75769f-e576-493f-9c3b-20b9879d2779:3 | raw selection |
| b22ce001a35e56683f315a5f1fa710460aea6ece07660fb50beb3c45b3cee045 |  | t_8e3a59b7-b7fb-4fcf-a76d-b3961393d58f:14 | raw selection |
| b7ca38f081c869ce15af1c8b77dcd4b9dbbce8387b42b9768711a89b4de25218 |  | t_056d1f28-9362-4689-86f4-e406d42b368b:11 | raw selection |
| f27e8a75d725c63ed3021de34e33c042ffd444e48f1b57db0d779110dd8b6208 |  | t_1be5293d-1731-435f-b472-1c2c308ba5cb:17 | refusal |
| b8f5a163144bc670b867b615a73d4f8591d6b41048ca1d0be628ed9e5f197684 |  | t_c7146fe7-486b-437c-870d-278077424fdb:2 | raw selection |

## xdev matched-tokens

| Slice | N | Eligible | Raw E/C | Delivered E/C | Compression E/C | Complete + / - | Refused | Missing support / other |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 227 | 194 | 34/96 | 34/96 | 0/94 | 38 / 36 | 0 | 0 / 199 |
| Eligible | 194 | 194 | 34/96 | 34/96 | 0/94 | 38 / 36 | 0 | 0 / 148 |
| History | 227 | 194 | 34/96 | 34/96 | 0/94 | 38 / 36 | 0 | 0 / 199 |
| xdev_current_scoped | 65 | 64 | 29/41 | 29/41 | 0/29 | 19 / 7 | 0 | 0 / 31 |
| xdev_earlier_implicit | 65 | 55 | 3/27 | 3/27 | 0/31 | 9 / 13 | 0 | 0 / 50 |
| xdev_earlier_scoped | 65 | 55 | 2/24 | 2/24 | 0/30 | 6 / 12 | 0 | 0 / 56 |
| xdev_joint | 32 | 20 | 0/4 | 0/4 | 0/4 | 4 / 4 | 0 | 0 / 62 |

Volumes give messages, serialized characters and matched tokens in that order. These are marginal additions after the empty prompt, with accepted evidence counted first and verified extras second. Unknown material includes possible alternatives.

| System | Necessary | Verified extras | Undetermined | Median / p95 / max ms |
|---|---:|---:|---:|---:|
| binder | 148 / 47347 / 20665 | 55 / 17469 / 7675 | 1106 / 340626 / 152659 | 12532.4 / 20008.4 / 31695.3 |
| Compression | 157 / 49284 / 21745 | 0 / 0 / 0 | 13447 / 3836835 / 1773324 | 1463.2 / 1859.1 / 3804.1 |

### Individual completeness losses against Compression

| Request ID | Missing supporting IDs | Other missing IDs | First visible failure |
|---|---|---|---|
| 70a87bfd91c8ea3d5b84cdc9d8109c9631df4b9fbe57f793c652e26fe540504f |  | t_a8c7344f-494e-4e40-a84a-3cec138225a3:1, t_a8c7344f-494e-4e40-a84a-3cec138225a3:16, t_e42f8070-a0ab-4703-9151-4e8c21cb6c8c:7 | raw selection |
| bcedef9fc046f51eec31a7e159fdc568d46b6ae377c84729eab2a3813842be2e |  | t_037326b1-c435-4f80-8c06-88813debae6c:5 | raw selection |
| 5779d584ad08209d9782e46fbfa31528f2c7d5805c80619c7728065fccdeb24b |  | t_28348da0-c075-4a6c-9d72-5e92ac853788:13 | raw selection |
| b727f3f111c58d6b1a4db141dc20c43c43cf9f0a038c23415b44ed435fb83c2c |  | t_d6080d47-a5cc-43a6-a7de-34585da80041:11 | raw selection |
| 3640038ca3070aafc518b13156acb6ce12a397131655bae7a94cccf06f0ce268 |  | t_eb054c61-f186-4bf5-863e-5a8c5a4c241c:3 | raw selection |
| a5cb75062deb63e477c55ecaeb3759a31118a9e304b688caaca62259170f4456 |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 5e65370a426bffcca21fc3b24ffc40505d28379df036440692ff8d6d4a2e821f |  | t_e42f8070-a0ab-4703-9151-4e8c21cb6c8c:7 | raw selection |
| f711a983165a0016dec3e07583a7e9a31aba0c343ed52212a7053856d9af3f56 |  | t_037326b1-c435-4f80-8c06-88813debae6c:5, t_037326b1-c435-4f80-8c06-88813debae6c:7 | raw selection |
| 7d8cb5b2e1a73c769f2da7bbe61050756872936c57f971249bddcf63a929bfca |  | t_eb054c61-f186-4bf5-863e-5a8c5a4c241c:3 | raw selection |
| 7adf9f2aaf28260cb5d4e89625ddb25376faaff07a4f9761b750529974307a94 |  | t_74153fd3-0b50-4cb0-8220-8a9a00dc8861:5, t_74153fd3-0b50-4cb0-8220-8a9a00dc8861:6 | raw selection |
| cfbf28a013c6f6bc3fd90b0403b5eb3fb01876bebd2c9a564e7d097ae4524ec1 |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 713183d0eb54f8c04e57fb8f58fd1a524540f0fb21c819ecf9b3473dc00bd95e |  | t_0737c5f8-dd4a-46e7-b6d5-a5e19d4c943e:6 | raw selection |
| ada660bdb68a22eed1d4f662b5e0d71175aab9b48abdafe026699c5f37a01985 |  | t_037326b1-c435-4f80-8c06-88813debae6c:5 | raw selection |
| 1fc5011a2690f7c74b1118f74ee74d5489a5f3732efa1297bdf936c334b3bc5d |  | t_c7146fe7-486b-437c-870d-278077424fdb:2, t_c787d1de-dd5f-41ef-b819-11d9b2cc0b2c:13 | raw selection |
| 70850eac27865e4e0c4335551f4356d3333094c88a921b24d149fe1a814f1d0d |  | t_28348da0-c075-4a6c-9d72-5e92ac853788:13 | raw selection |
| 4c8126b97797b5b44bf8f93782235a83021eb140149245e5df1004a35f764075 |  | t_1dc1d965-7729-49a9-87ee-553a147f79c1:3 | raw selection |
| b261f2c942b1ec3cead7fb3b17955c83414c2ba4b72c2d30f620def08b7d49a9 |  | t_86fe2fca-0b7e-4277-8a8a-4fc0f0591ee9:5 | raw selection |
| d52480d03923c3c88b29fd5e3d0f73d894b9e77b96818b64fbfefb91679dec89 |  | t_c787d1de-dd5f-41ef-b819-11d9b2cc0b2c:13 | raw selection |
| 17977485479e937ef01639667c0bcc72371139fb67f3e8104dbebf75a8d69a6d |  | t_4ad2ba60-b6e6-4044-9152-e51bd2cc8976:12 | raw selection |
| 7d48c0e898911f0ec0ca961c81d418fbf5e274535ab26b49767c3c80173e4a3f |  | t_0737c5f8-dd4a-46e7-b6d5-a5e19d4c943e:6 | raw selection |
| b733c556ca38df6379fcf0bcc3e250c1a521884dbe112e0dabf6a7db4f7a1f56 |  | t_0737c5f8-dd4a-46e7-b6d5-a5e19d4c943e:6 | raw selection |
| 1ffb932de271dec6e84c2b3fd5ca6047d2b5735e2c6db91cdd7397359f56e262 |  | t_e42f8070-a0ab-4703-9151-4e8c21cb6c8c:7 | raw selection |
| cc1b107a77d206f0c59095eed39d92a032e0f09f4d812d9ee9d1443dba0f8bd8 |  | t_b8b6e6bf-433f-4965-a74d-caa42903fb00:16 | raw selection |
| fea77b526c6a9c08ad86132463a88425bbebe2653e67fbee93fb1000a668f00f |  | t_c7146fe7-486b-437c-870d-278077424fdb:2 | raw selection |
| 0529e36524894be03d06f661defdf1177b28df7a51e56f4ee1e0a00fdb5ca666 |  | t_74153fd3-0b50-4cb0-8220-8a9a00dc8861:5, t_74153fd3-0b50-4cb0-8220-8a9a00dc8861:6 | raw selection |
| 873737f3d375e92adb5f046286abcdd6c4695f2b9c599f1783d8c58a594700ca |  | t_4ad2ba60-b6e6-4044-9152-e51bd2cc8976:12 | raw selection |
| 48e2886d874afa26c21af2ffc712a33d4869e96c2bacb342ebfdc0c2e21cde16 |  | t_1cf669a3-2a49-4ac7-8a35-90e41b1227ee:1 | raw selection |
| 4e6bc25986102c7fa3b543804437c9c5c6bffdeb270d89ea234145eb8dbd7500 |  | t_86fe2fca-0b7e-4277-8a8a-4fc0f0591ee9:5 | raw selection |
| cf2f357e19e35de920bc505f552f0c1898b12b0a117d52eff2c1dec24c891c83 |  | t_037326b1-c435-4f80-8c06-88813debae6c:5 | raw selection |
| f7fb84fc4d2f5f0740fc3a0b06013e0e8c4dce74aebed7f4635fe4e7f493ec93 |  | t_f15f8d76-1a8d-49c4-8f6d-4d03d6a0bb10:12, t_f15f8d76-1a8d-49c4-8f6d-4d03d6a0bb10:2 | raw selection |
| ed6b1cf938deb193f90bb57e221bf8aa09ee99f86936cd76769ead6a813cd18f |  | t_28348da0-c075-4a6c-9d72-5e92ac853788:13 | raw selection |
| 45b90f6523b3bb5f8caabb64f5f603ab28eebf9d8c173ae831a3b8fd94b132f1 |  | t_c8e8675d-bcc3-4871-8fa5-c02cd35654f0:13 | raw selection |
| b22ce001a35e56683f315a5f1fa710460aea6ece07660fb50beb3c45b3cee045 |  | t_8e3a59b7-b7fb-4fcf-a76d-b3961393d58f:14 | raw selection |
| c9cec946d19df8198d3c2d0b5a7b38f089c42c4b37ce0aaf6d7934700c5be24d |  | t_c787d1de-dd5f-41ef-b819-11d9b2cc0b2c:13 | raw selection |
| b7ca38f081c869ce15af1c8b77dcd4b9dbbce8387b42b9768711a89b4de25218 |  | t_056d1f28-9362-4689-86f4-e406d42b368b:11 | raw selection |
| b8f5a163144bc670b867b615a73d4f8591d6b41048ca1d0be628ed9e5f197684 |  | t_c7146fe7-486b-437c-870d-278077424fdb:2 | raw selection |
