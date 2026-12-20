# Cross-window reanalysis of existing decisions

No new selector calls. The stored scores and decisions were joined to deterministic owner lists reconstructed only for the three presentations already scored by swap_controls.py. The raw input comes from value-swap-fit.json. For every endpoint and order, the number of required originals disjoint from all literal-bearing windows matches the saved cross_needed field. Both checkpoints use identical histories per condition.

## Original presentation

The unit is one required original without the identifying literal in the 539 same-field pairs. A cross item shares no encoder window with any message containing that literal. Lengths are means in messages. Gap is the nearest literal in same-conversation message indices. Support means the published support ID list.

| Window | IDs | Requests | Families | Total | Own | Rival | Gap | Literals | Support | e8 | f1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shared | 1413 | 960 | 149 | 38.75 | 19.36 | 19.39 | 3.43 | 1.85 | 46 | 750 | 986 |
| separate | 312 | 286 | 84 | 41.94 | 21.4 | 20.53 | 8.03 | 1.26 | 0 | 183 | 34 |

## Omission and relative score

K is the reference set size for diagnosis only. For an omitted ID, definitely in means fewer than K other IDs have equal or higher margin. Definitely out means K or more score strictly higher. Other ties depend on tie-breaking. A direction is a higher score under its correct request than under the paired request. A switch needs actual inclusion on its own side and exclusion on the other. Own only removes the rival and can change windowing.

| Window | Model | N | Miss | Definitely in K | K tie | Definitely out | Direction | Switch | Own only kept |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shared | e8 | 1413 | 663 | 152 | 7 | 504 | 830 | 258 | 706 |
| shared | f1 | 1413 | 427 | 83 | 0 | 344 | 1321 | 847 | 1067 |
| separate | e8 | 312 | 129 | 22 | 0 | 107 | 150 | 28 | 187 |
| separate | f1 | 312 | 278 | 18 | 0 | 260 | 162 | 26 | 119 |

## Same request and same ID under block reversal

Each matched observation holds request, evidence, source, length, identifier distance, support type and rival content fixed. It also changes block position and can change rendered local chat number and token neighbors. The two strata show whether the target conversation is first or last when the item shares a window. S-only and X-only count discordant selections. Multiple IDs of one family are correlated.

| Group | N | Requests | Families | e8 S | e8 X | S-only | X-only | f1 S | f1 X | S-only | X-only |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All flips | 420 | 368 | 89 | 240 | 236 | 48 | 44 | 252 | 42 | 223 | 13 |
| Shared first | 407 | 359 | 87 | 232 | 232 | 43 | 43 | 248 | 42 | 219 | 13 |
| Shared last | 13 | 13 | 7 | 8 | 4 | 5 | 1 | 4 | 0 | 4 | 0 |
| Marked support | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |

## Same request and presentation, different required IDs

Each qualifying request contributes its own mean on each side. Request identity, presentation, history lengths, rivals, literals and family stay constant. Message meaning, support role and position can differ.

| Order | Model | Requests | Shared retained fraction | Separate retained fraction |
| --- | --- | --- | --- | --- |
| original | e8 | 168 | 0.631 | 0.6131 |
| original | f1 | 168 | 0.631 | 0.1548 |
| reverse | e8 | 134 | 0.6194 | 0.6866 |
| reverse | f1 | 134 | 0.653 | 0.1716 |

## Original order by observed covariate

Each section below is descriptive. Rows adjust for only the named covariate. The matched analyses above remove more between-case differences.

| Factor | Value | S N | S e8 | S f1 | X N | X e8 | X f1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| support | False | 1367 | 735 | 950 | 312 | 183 | 34 |
| support | True | 46 | 15 | 36 | 0 | 0 | 0 |
| position | first | 785 | 418 | 587 | 76 | 51 | 6 |
| position | last | 628 | 332 | 399 | 236 | 132 | 28 |
| gap | 1-2 | 838 | 445 | 637 | 51 | 21 | 2 |
| gap | 3-6 | 373 | 176 | 229 | 69 | 28 | 8 |
| gap | 7+ | 202 | 129 | 120 | 192 | 134 | 24 |
| rival messages | 1-15 | 276 | 157 | 198 | 41 | 21 | 4 |
| rival messages | 16-25 | 913 | 463 | 648 | 207 | 123 | 26 |
| rival messages | 26+ | 224 | 130 | 140 | 64 | 39 | 4 |
| total messages | 1-30 | 269 | 152 | 187 | 31 | 14 | 3 |
| total messages | 31-45 | 806 | 410 | 581 | 172 | 92 | 8 |
| total messages | 46+ | 338 | 188 | 218 | 109 | 77 | 23 |
| service | Events_2 | 2 | 2 | 1 | 0 | 0 | 0 |
| service | Flights_1 | 646 | 345 | 431 | 193 | 125 | 26 |
| service | Movies_1 | 254 | 165 | 167 | 32 | 15 | 3 |
| service | Restaurants_1 | 511 | 238 | 387 | 87 | 43 | 5 |

## Matched switchers by original

Each row identifies the saved pair index (zero based), endpoint case and original, placement of the target when shared, gap and whether the original is explicitly marked support. The two scores for each checkpoint are shared then separate inclusion.

| Pair | Case | Original | Shared placement | Gap | Support | e8 S/X | f1 S/X |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 26b10b0e4c00ee4dff68d4924576e2439676adee539ca6196a99e02d0927824e | sgd:37_00092:12 | first | 7 | False | 0/0 | 0/0 |
| 10 | 6a7e5bc7a40da8e3c89b7871c1b714dda695c08dce2b469d09ad92638c595680 | sgd:1_00014:10 | first | 8 | False | 1/1 | 1/1 |
| 18 | 5c29e5377343cfa741ad744766c46162e70e2adc4930f64e12c6585c77cead69 | sgd:12_00118:2 | first | 2 | False | 0/0 | 1/0 |
| 18 | 5c29e5377343cfa741ad744766c46162e70e2adc4930f64e12c6585c77cead69 | sgd:12_00118:6 | first | 6 | False | 0/1 | 1/0 |
| 18 | f42115ab7892d97db8773df3fcb049b83fb93235bdae9285673f87c900cc7e33 | sgd:12_00121:0 | first | 2 | False | 0/0 | 1/0 |
| 19 | 8b4aa35c423a578707651c0e6cc53728c2fb51b627c48cb5708c75581df63d67 | sgd:12_00118:0 | first | 6 | False | 1/0 | 0/0 |
| 20 | 0355e7fb486fea08e6fc5939a2af857e05f742084e78468b80f081042aa4312e | sgd:1_00121:12 | first | 12 | False | 1/1 | 0/0 |
| 20 | f890a918ce80a6bfebd33ba0ea3ff1dd5e3f850d89b3015c12221b461962c2b3 | sgd:2_00000:14 | first | 5 | False | 1/1 | 1/0 |
| 22 | e84b514c763e9d5741d00a61bae21e16b470c023208b58d33f0cfd47494df299 | sgd:37_00079:10 | first | 8 | False | 0/1 | 1/0 |
| 23 | bdb497203f0d8aeccf8ca3b9f571107aa1a8bc77cdbbe0ab15f10fc3ed54e765 | sgd:37_00079:10 | first | 8 | False | 1/1 | 1/0 |
| 24 | e2122d3c7cd09b0d7a7be842d64e9a2d51a1aa1c5b5888be2b429fb8c4534f23 | sgd:37_00079:10 | first | 8 | False | 0/1 | 1/0 |
| 28 | 87eed58907657597791fdd5a2cd29927963ae49724065267d8e0157ebb2e21b1 | sgd:2_00015:10 | first | 8 | False | 1/1 | 1/0 |
| 29 | 0f79203760ff854ea39653c69094b3e9232579178a537d01a2931ef5a92d9082 | sgd:1_00074:12 | first | 10 | False | 0/0 | 0/0 |
| 32 | bc50c0c50368e782f8d81260394f56de7c25b922fc6d7507045e719502ed712c | sgd:37_00070:10 | first | 8 | False | 1/1 | 0/0 |
| 39 | ddf8574c31f187bf653a2c7e2711c623a4abf72d84d36642e143b7de20f85d86 | sgd:1_00022:10 | first | 10 | False | 1/1 | 0/0 |
| 41 | 1fab4f2460161210eb483093ec12d9e62a2114f0f90fc9970315912fd2a4a26b | sgd:37_00016:10 | first | 8 | False | 1/1 | 1/1 |
| 42 | 36d4a530372cda6f55e11516d906c7d97581efca9dcfc09d146ba2e4e7faa31b | sgd:37_00016:10 | first | 8 | False | 1/1 | 0/0 |
| 42 | d54d7f54cbdc462ce41031ebab7793c2f4cd4ca7b8810f160ff581257ca37d3b | sgd:37_00105:2 | first | 2 | False | 1/0 | 0/0 |
| 43 | 38187583a6ababbcc8119199124f334d33d2ca512b189b45a0ae96fc235267ae | sgd:37_00016:10 | first | 8 | False | 1/1 | 0/1 |
| 43 | 7422f7af36743b5b82a8167f56fec6cf3b3d6e48e8d5fa855fb35153b51fa2f3 | sgd:37_00105:2 | first | 2 | False | 1/1 | 0/0 |
| 44 | 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | sgd:1_00007:10 | first | 8 | False | 1/1 | 0/0 |
| 45 | 86d4946218a676419227b53c46dad412f9d14157060a35dc180cea81fbe984df | sgd:37_00075:2 | first | 10 | False | 1/1 | 0/0 |
| 45 | 86d4946218a676419227b53c46dad412f9d14157060a35dc180cea81fbe984df | sgd:37_00075:4 | first | 8 | False | 1/1 | 0/0 |
| 46 | 4596c2d6780dda9ab2473882908cb0052e592b0c646c83aeaa2aa50ba6381b4d | sgd:37_00002:18 | first | 9 | False | 0/0 | 1/0 |
| 47 | 085a8d3e32e66815a498590e821c8c98b3838f81579917741c41bd65a8ab1fba | sgd:37_00100:8 | first | 6 | False | 0/0 | 1/0 |
| 47 | a25c39643cfe629c61a750b9ca8925c764a0271e42110ea50154f324624edb77 | sgd:37_00108:8 | first | 8 | False | 0/0 | 1/0 |
| 48 | 18cfd1a923eefbc27d2d3df07c0273cac91f79d0751a8300850d64496451d1b2 | sgd:37_00100:8 | first | 6 | False | 0/0 | 1/0 |
| 49 | 42bdf5313671b4dbbdc29b866bea48f93647d8f1c8a4990ea473fc84f26b7a2c | sgd:37_00100:8 | first | 6 | False | 1/1 | 1/1 |
| 50 | 8695e5842d5657514e1dbfdc9a782709631ccad6e8f954885dadfcbdcb7ee2e9 | sgd:12_00105:2 | first | 8 | False | 1/1 | 0/0 |
| 51 | bc429aa7470b36b344da7da2a4371792333560f786712833daa7cb126c0e2542 | sgd:12_00105:10 | first | 8 | False | 0/0 | 1/0 |
| 51 | bc429aa7470b36b344da7da2a4371792333560f786712833daa7cb126c0e2542 | sgd:12_00105:8 | first | 6 | False | 0/0 | 1/0 |
| 52 | 777fae4ce6219f749881daea2c00a7d061b78a8abb9461000bdcc4feb791c767 | sgd:12_00105:2 | first | 5 | False | 1/1 | 1/0 |
| 54 | 9ea1eb2f189be91492149f0b87956f5fa3bcaa39d8ef6b055f60a7ffe1d367a3 | sgd:1_00042:2 | first | 6 | False | 1/0 | 0/0 |
| 54 | 9ea1eb2f189be91492149f0b87956f5fa3bcaa39d8ef6b055f60a7ffe1d367a3 | sgd:1_00042:4 | first | 4 | False | 1/1 | 0/0 |
| 56 | 38b09149a664e9c4669ddf8ef1c7de4869cdaae924aa53150946a0bab20ccac7 | sgd:2_00008:12 | first | 12 | False | 0/0 | 1/0 |
| 56 | afe75ca5d9cdb6d2c94ab81b8bddcc86a56c3277c646981a530d79834bf573e8 | sgd:2_00072:12 | first | 10 | False | 0/0 | 0/0 |
| 57 | 5196342251f68b5d84f1341ca71c0b90469aeb299afbb145505cb4e34d70b04f | sgd:2_00008:14 | first | 14 | False | 0/0 | 1/0 |
| 57 | 7f16c3e222ffcc01f97b584e60e4b87f6e664862c452d7adbe553da78b9534ba | sgd:2_00072:10 | first | 8 | False | 0/0 | 0/0 |
| 60 | b132f37039e1142e3e0b9432e803df705ff5bdffa42ed531ce57f96c43e1a9b7 | sgd:37_00021:16 | first | 14 | False | 1/1 | 1/0 |
| 60 | 4f6c52e4e43151d454580a5306aac3efe3858b08186f2b29724c59991b8400c9 | sgd:37_00071:8 | first | 8 | False | 0/1 | 0/0 |
| 62 | 2d247aa4d845ebee6f6edcb52ac370559a18d6b70f7005757cc8be4de6c4f799 | sgd:2_00046:10 | first | 6 | False | 0/0 | 0/0 |
| 67 | c719ffca587b2ba45da60d97f369c371ba45c09c61cf23412c6d7fd2b0eabd35 | sgd:1_00057:0 | first | 8 | False | 1/1 | 0/0 |
| 67 | c719ffca587b2ba45da60d97f369c371ba45c09c61cf23412c6d7fd2b0eabd35 | sgd:1_00057:2 | first | 6 | False | 1/1 | 1/0 |
| 71 | 608f78eb0db64c8059a15d2ebee618ccf9f71cb3b58404d3609b8281f98c76dc | sgd:1_00079:14 | first | 10 | False | 0/0 | 0/0 |
| 72 | a74cbf5516b6167d4d7a973278280ed1937db92b3f6554102d3364dd570038a5 | sgd:1_00079:14 | first | 10 | False | 0/0 | 0/0 |
| 73 | 3a48a520c0f676b91b24a565242adcb560acb509b91372cfc9286a59a39ca532 | sgd:2_00038:10 | first | 6 | False | 0/0 | 1/0 |
| 82 | e9055da6cf90addbd4d32b1bad82c5dbfca7b58261e014c7194a394bb8a0a40f | sgd:37_00082:16 | first | 5 | False | 1/1 | 0/1 |
| 83 | af65ab7e42ceca0cf9b225d9c330225b931a84398910d91df5a0b71ad40e3d42 | sgd:37_00082:16 | first | 5 | False | 1/1 | 0/1 |
| 84 | 808f6b255ec883a1b4ba5b1fdb8f8c0381f55c69674dfea0c2222e80ca548fb4 | sgd:37_00082:16 | first | 5 | False | 1/1 | 0/1 |
| 86 | 3bf1ddc07a7f91d4ff038377ce8837b2839a2950715bf507aab1c8e2f75eb4de | sgd:12_00077:4 | first | 4 | False | 0/0 | 1/0 |
| 86 | 3bf1ddc07a7f91d4ff038377ce8837b2839a2950715bf507aab1c8e2f75eb4de | sgd:12_00077:8 | first | 8 | False | 0/1 | 1/0 |
| 87 | a29a6ac52c41d3d726548325902599194fdf4333dda66d9ee24778df55b0d818 | sgd:12_00077:4 | first | 4 | False | 1/0 | 1/0 |
| 87 | a29a6ac52c41d3d726548325902599194fdf4333dda66d9ee24778df55b0d818 | sgd:12_00077:8 | first | 8 | False | 0/1 | 1/0 |
| 87 | 49e726d35654d5ac3d73efaa02cb88d8ef96f850d5afeb65a167d560d4ee08ad | sgd:12_00114:0 | first | 2 | False | 0/0 | 1/0 |
| 88 | e395d65b986942805415d22d94ba341c1adb7aadda006079858f9b5c67d599c2 | sgd:12_00077:4 | first | 4 | False | 0/0 | 1/0 |
| 88 | e395d65b986942805415d22d94ba341c1adb7aadda006079858f9b5c67d599c2 | sgd:12_00077:8 | first | 8 | False | 0/0 | 1/0 |
| 89 | 2b8613cf64b501a841bfa79df0f7b9fcc0ac2b843dd09928b8f6902b4f68d769 | sgd:1_00064:14 | first | 12 | False | 0/0 | 1/0 |
| 99 | 704475da02c7faea1cc433af3d4d3f92ebb358bd08985480854d51f5817ba6ea | sgd:2_00025:12 | first | 7 | False | 0/0 | 1/0 |
| 102 | af41bc8119b80181d96e559ebe3241693f58deb0d18e51ba320b16b00748d19f | sgd:37_00092:12 | first | 7 | False | 0/0 | 0/0 |
| 105 | a4f4dfbbc57390246bae9a5d1b469271011e4c42c7e014c4f57b915f6d19addb | sgd:37_00009:10 | first | 8 | False | 0/0 | 1/0 |
| 105 | cce2248c886fa312676fa6bac42bb89cdf47307a83ddb3ed3448fc304504b146 | sgd:37_00083:12 | first | 10 | False | 1/1 | 1/0 |
| 106 | b14423d6b3df7abe77feda8fdb5abcde46e8d01905a542a18294e70a164ff31c | sgd:37_00008:4 | first | 2 | False | 1/1 | 0/0 |
| 107 | 9fbc10a462040086b0a6ac51c03cf903668637b6c4a3fa64b577003814fe2481 | sgd:37_00008:10 | first | 8 | False | 1/1 | 0/0 |
| 108 | 0b991388cae5fb9b0c59628c3c5bb33a64c5280e544f8e1e7e81241ed7c2ea3c | sgd:37_00059:12 | first | 10 | False | 1/1 | 1/0 |
| 108 | 304f1a2cc0b0db7b87e9ae98ab6e79d9d396ecb336184d8ca651c24325881e08 | sgd:37_00093:4 | first | 2 | False | 1/1 | 1/0 |
| 109 | 1a6890578f6c3061148aba057fbe28f380a1ec87e96c78d825a68ff2fdd4e70f | sgd:37_00059:12 | first | 10 | False | 1/1 | 1/0 |
| 109 | df05fdc9daed587817442745f941bff0c0bc424a09b68d5633f01c36d94e5cee | sgd:37_00093:4 | first | 2 | False | 1/0 | 1/0 |
| 110 | 2d6b865361883a52e92266f98505396f9e0e57e292bdeca462cbe3beda660016 | sgd:37_00059:12 | first | 10 | False | 1/0 | 0/0 |
| 110 | a9be0398c39feaa7c53997f3317f2cfa073f6c4c6eb9a9d80abe96637c4bab63 | sgd:37_00093:12 | first | 3 | False | 0/0 | 1/0 |
| 110 | a9be0398c39feaa7c53997f3317f2cfa073f6c4c6eb9a9d80abe96637c4bab63 | sgd:37_00093:6 | first | 4 | False | 0/0 | 1/0 |
| 111 | 7f1f98902be1f32bf0afd0c7511b06eabdd0da30740afb9458070aac3022cc60 | sgd:37_00059:12 | first | 10 | False | 1/1 | 1/0 |
| 111 | dc6142fe14c63784080b63eaf638bb2232227dc06ca42e60e4cab40e9cc49707 | sgd:37_00093:2 | first | 4 | False | 1/1 | 1/0 |
| 112 | b105a5f715bd684e9de20fe6e38ff9daa17c47107ee7c9f8c8cfdcdebb58828a | sgd:37_00093:2 | first | 4 | False | 1/0 | 1/0 |
| 112 | b105a5f715bd684e9de20fe6e38ff9daa17c47107ee7c9f8c8cfdcdebb58828a | sgd:37_00093:4 | first | 2 | False | 1/0 | 1/0 |
| 118 | 2f078473ac61046bc53389690612d921a6be0b677916e746330b9fab65a72567 | sgd:12_00070:6 | first | 6 | False | 1/0 | 1/0 |
| 118 | 2f078473ac61046bc53389690612d921a6be0b677916e746330b9fab65a72567 | sgd:12_00070:8 | first | 8 | False | 1/0 | 1/0 |
| 119 | f7201927e1291cda23f409d0ffb617f44c965ba2dbd0c638778dd4a2e1f4c7fa | sgd:1_00090:10 | first | 8 | False | 0/1 | 1/1 |
| 119 | 66dfd672108c1318bff91b2e05bdd2845822bf70640cc3946a9574b901adc0cf | sgd:2_00055:14 | first | 12 | False | 1/1 | 0/0 |
| 124 | 2a5e446ea75fcbc00a8d8633a7bb48ef0cef01fd32cee1a7bde74799a4bef85b | sgd:37_00082:16 | first | 5 | False | 0/0 | 0/0 |
| 126 | 9796045e2c29915a87ff15ee45eadb14d21b3459a7a9968a4f9ab5522f15340e | sgd:37_00082:16 | first | 5 | False | 0/0 | 0/0 |
| 127 | b04363994050e11b94d21fe7deee7a196ac7f4301b3ff48b3407cdebf94feeed | sgd:37_00082:16 | first | 5 | False | 1/1 | 0/1 |
| 130 | 0d993f407dfad229b3aeff8b161506601af2482df5fa286f4b91d9425c3bbcc9 | sgd:37_00118:0 | first | 4 | False | 0/1 | 0/0 |
| 132 | 421a4a63d0584defea4f58e40694dbd818e659e4519f9f596955fbf43b178f2b | sgd:37_00118:0 | first | 4 | False | 0/1 | 0/0 |
| 133 | 344af7378951358c8bbff637f5b021d91cfb231108ae7f133555d40d45c3c20d | sgd:37_00094:8 | first | 6 | False | 0/1 | 1/0 |
| 134 | 72fe3bef0affb55e93df255ec9fe0e3866921f6f7b2751d4e644a263cc4fe9d1 | sgd:37_00094:8 | first | 6 | False | 1/1 | 1/0 |
| 135 | df7ca517b1ee011a7135afc32a9bd47f5d653cb7a3b3c1983366db1293fd18fe | sgd:37_00094:8 | first | 6 | False | 0/0 | 1/0 |
| 137 | 1ed47a78058bfea2b452cbdbe15c54961aee755a3f15104e4ed4df9c27336294 | sgd:12_00077:4 | first | 4 | False | 0/0 | 1/0 |
| 137 | 1ed47a78058bfea2b452cbdbe15c54961aee755a3f15104e4ed4df9c27336294 | sgd:12_00077:8 | first | 8 | False | 0/0 | 1/0 |
| 137 | 81d3bf1189e3657531ca20d876f6e673ee3eade576f7d50426c0b10c9ca1a442 | sgd:12_00114:0 | first | 2 | False | 1/0 | 1/0 |
| 138 | accf0bef4c1fea64b820a4b5c71153d751941836a408203c5bf1cd928999434c | sgd:12_00077:0 | first | 8 | False | 1/0 | 0/1 |
| 139 | 2b1ffc9a8d1cd0eff95891b45c2813dafdab607101b66976baacb12322b3aea0 | sgd:2_00069:10 | first | 10 | False | 0/0 | 0/0 |
| 143 | 48f93adbe1df1da2fec156873ed5a32789cc049c8eb84a479a8b8643251fca38 | sgd:37_00021:16 | first | 14 | False | 1/1 | 1/0 |
| 143 | 62066d82586dd53983e95fb3e6a3d014a9f693848235df2fa33a5647bec0357a | sgd:37_00071:8 | first | 8 | False | 0/1 | 0/0 |
| 144 | 670ecf93286e592c9e799cfea8a0cf61d01e01f60e09c1ad4c0c234f606c1180 | sgd:37_00021:16 | first | 14 | False | 1/1 | 1/0 |
| 144 | f41186cb90db9521010f703bae2523004d91a972c7baec4d0895dd6a6386abaf | sgd:37_00071:8 | first | 8 | False | 0/1 | 0/0 |
| 145 | 7d7578f28687f8bd098671be8b8ed718408974fb22797a89d7c3d3b95241b510 | sgd:37_00021:16 | first | 14 | False | 1/1 | 1/0 |
| 145 | b0cd608884e1237171a29fd6872ea43839e3c4fa128b9e429af2f950f9d9b381 | sgd:37_00071:8 | first | 8 | False | 1/1 | 0/0 |
| 148 | b1e864417135dacbe0fb5d87cca36d15bfca5adc054ef9e7f8967e09b289082a | sgd:37_00046:14 | first | 5 | False | 0/0 | 0/0 |
| 153 | a9524be7e17aa0940452ade30000d3930ca6ee3b43ac24deb4f6ce49f2c6adbd | sgd:37_00017:12 | first | 7 | False | 1/1 | 1/1 |
| 153 | 68d30cf04fb43c1a27d76f2bc2afad64f8643df87d0c2a9977031696fd2e185c | sgd:37_00047:14 | first | 12 | False | 1/1 | 0/0 |
| 157 | 0b45cf52cdbfd7c12696411bf4db3180d20562e92e67f01887dbf3f8103bd92b | sgd:2_00019:10 | first | 8 | False | 0/1 | 0/0 |
| 157 | 0b45cf52cdbfd7c12696411bf4db3180d20562e92e67f01887dbf3f8103bd92b | sgd:2_00019:4 | first | 2 | False | 0/1 | 1/0 |
| 158 | 2d6381b9e3238bcd607878e07d87238b09b9657757c489beb55c48d5a1bbf248 | sgd:2_00019:2 | first | 2 | False | 0/0 | 1/0 |
| 159 | 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | sgd:2_00019:2 | first | 2 | False | 1/0 | 1/0 |
| 160 | 2a877db69089215ba8d29bc67f6efe821e87ef92a0aaffc9e2d4d0b46c6cf768 | sgd:37_00034:8 | first | 4 | False | 0/0 | 1/0 |
| 161 | 100c2da8d11d44d158979ef1450be055a22d22b7426910bcb5d0e1bd981ccaff | sgd:12_00064:6 | first | 4 | False | 1/1 | 1/0 |
| 161 | b812aaad4d1f16ef5477646cc29007f8a0a610b0a2213820bc5d4f224e963caa | sgd:12_00074:4 | first | 2 | False | 1/1 | 1/0 |
| 162 | 2218265814be1f464bd2c22b9359b090615f3c6cb6ee3653ce3e7c59f12c9658 | sgd:12_00064:6 | first | 4 | False | 0/1 | 1/0 |
| 162 | 8e85741da4c7b34d314be0043f5ef789dca08319514814b6417cb6e61827a1fe | sgd:12_00074:4 | first | 4 | False | 1/0 | 1/0 |
| 163 | e407c0f779aa02942422729b825e42f9f93ea70d7a9cd7d5945a8d9f91df404a | sgd:12_00074:4 | first | 2 | False | 1/1 | 1/0 |
| 164 | 2abae6d4c66f48732c4c08de478d2f29a4196db2121c8add52dab2e7dba9c722 | sgd:12_00064:6 | first | 4 | False | 0/1 | 1/0 |
| 164 | 7b92b53b4df538321baedd5de138bca96c4ce1f1d2073179f1ca29fa9da32174 | sgd:12_00074:4 | first | 4 | False | 1/1 | 1/0 |
| 165 | 5e7fb0fbcbd1316af9c602e695232c179dd3a63e791846e051c43aaa5cf2e738 | sgd:12_00074:4 | first | 2 | False | 1/1 | 1/0 |
| 166 | 6ad2b07b7a0751fcbe5950b0728d3a51228bbc2f04d6e39fd5d5d53c380f8296 | sgd:12_00064:6 | first | 4 | False | 1/1 | 1/0 |
| 166 | a2f35868af7a5015b6992cdc45862602dd8a77eba4b79a44dd599ce23a26a2c8 | sgd:12_00074:4 | first | 2 | False | 1/1 | 1/0 |
| 167 | a70fcc7a2844addb1be5adb1940458556d0bf198f2ebf5b7859392abd7187a8f | sgd:12_00074:4 | first | 2 | False | 1/1 | 0/0 |
| 172 | 337d11eab4561f2bfb3cbe5fbb23c8b8fa316b418a7f1018500dd2b019abac44 | sgd:37_00008:10 | first | 8 | False | 1/1 | 0/0 |
| 172 | 337d11eab4561f2bfb3cbe5fbb23c8b8fa316b418a7f1018500dd2b019abac44 | sgd:37_00008:4 | first | 2 | False | 1/0 | 0/0 |
| 173 | 95bd16151f1ac882616d49d2d5aaa39d838f11735d7f4192b6acf95f30a8dd04 | sgd:37_00008:10 | first | 8 | False | 1/1 | 0/0 |
| 173 | 95bd16151f1ac882616d49d2d5aaa39d838f11735d7f4192b6acf95f30a8dd04 | sgd:37_00008:4 | first | 2 | False | 1/1 | 0/0 |
| 174 | b5d5a4ded75c3db54312c65d7fdc95176961383e39573f1d2b41bd4d12476455 | sgd:37_00008:10 | first | 8 | False | 1/1 | 0/0 |
| 176 | 0be949d41b6f47e4995689a7309eeb8aa6e3e4def35589707895ffc0c6e4d14f | sgd:37_00058:10 | first | 10 | False | 0/0 | 0/0 |
| 177 | 955f811d53dcc6c4b94bfca553b94cee3df1fba883109c0107932b18cd916031 | sgd:37_00030:10 | first | 4 | False | 0/0 | 1/0 |
| 177 | 11b12ceab4155b48ba22f474c8a300d9ab7678ddbd98658333a6d9b4d2b17db2 | sgd:37_00058:10 | first | 8 | False | 1/1 | 0/0 |
| 178 | d26ce64646cd616162b7334f3d673d675757654541e8dd86cefbf58beeff1bb8 | sgd:37_00030:10 | first | 4 | False | 0/1 | 1/0 |
| 178 | 55e32287a1046d80f3901e3209a7cd39b463d28b3a66f72320066941c214a96a | sgd:37_00058:10 | first | 8 | False | 1/1 | 0/0 |
| 179 | c6daec9e5cf503c2314043129be1dc7446e269089b6e3abe7492f0848f234f30 | sgd:37_00058:10 | first | 10 | False | 0/0 | 0/0 |
| 180 | ed08020a6b42d4222c5adca8f1b2b47c22cce0ef6d014d81b7f816eead582c7c | sgd:37_00030:10 | first | 4 | False | 0/0 | 1/0 |
| 180 | e56083b08919f70a2425dbe0ec6181b7826ec443fe6b3992d2ac7c82b58d0271 | sgd:37_00058:10 | first | 8 | False | 1/1 | 0/0 |
| 184 | 57a5353c4a8d4078c0c3523e90fb03e9f7098f247a3e4efad07350fe8e79064b | sgd:37_00050:10 | first | 6 | False | 0/0 | 0/0 |
| 185 | 67297ce849499e683ceb534188e9c9af8e184bd8e8d1eaa1b29534d924728693 | sgd:37_00050:10 | first | 6 | False | 0/0 | 0/0 |
| 186 | c102efb7fbcf12a4e3d7fc245325139f4c36ad6576eb7f75f9edd6555faa82ee | sgd:12_00070:6 | first | 6 | False | 1/1 | 1/0 |
| 186 | c102efb7fbcf12a4e3d7fc245325139f4c36ad6576eb7f75f9edd6555faa82ee | sgd:12_00070:8 | first | 8 | False | 0/1 | 1/0 |
| 187 | b30b9288515945392dca1d9f552fe6399f2ed6898eba1fbf775d44fb2cd03862 | sgd:12_00070:0 | first | 8 | False | 1/1 | 0/0 |
| 194 | 83f4b632ebd462fcf865b9af15f472d5b88c3a01f4a408bbecfd71cfc201ea1c | sgd:1_00124:14 | last | 1 | False | 0/0 | 1/0 |
| 195 | 247acd35a2469ca4d2166a944089905f7995e47d0008bd514399fe4ea9c31aed | sgd:1_00029:12 | first | 10 | False | 1/1 | 1/0 |
| 197 | aa420bf63aa488290580dfa1027f52ec1e749df9ce3c87543db6bafb49a3921d | sgd:37_00020:8 | first | 6 | False | 0/0 | 0/0 |
| 198 | beda770490084ef48fa52ef7c99b341e2888f4ca1384b61426dc6bf7e6986b5c | sgd:2_00059:14 | first | 12 | False | 1/1 | 1/1 |
| 201 | 403b97aab349b43dd8949d0a4ee71d7cc6abc685309b1450d9dbfbdd2446814a | sgd:1_00124:14 | last | 1 | False | 0/0 | 1/0 |
| 227 | 5ca6d904171f35a202b3b93b5f9a77ac0284dbabe8c154a92d94a9ec725d6406 | sgd:37_00112:6 | first | 6 | False | 1/1 | 1/0 |
| 227 | ca69127db48e8d15b8d6d151e72723b22db1f9583d8ab6934b35558e6434c896 | sgd:37_00127:10 | first | 10 | False | 0/0 | 0/0 |
| 228 | 7dc7b7569f5c2422fa076f59c87e37b79bd127ea370910e1d17e641c35b481d4 | sgd:37_00112:4 | first | 4 | False | 1/1 | 0/0 |
| 228 | 7dc7b7569f5c2422fa076f59c87e37b79bd127ea370910e1d17e641c35b481d4 | sgd:37_00112:6 | first | 6 | False | 1/1 | 1/0 |
| 228 | b2e82239299c1fde1ce2223c173cfd9e37e19cb241eafee1c93ccbe36be8e21c | sgd:37_00127:10 | first | 10 | False | 0/0 | 0/0 |
| 229 | 4d88c631901137ba99f44f185d7e69f750983441f4b1f380a2e2eea1c413b28f | sgd:37_00074:14 | last | 10 | False | 1/0 | 0/0 |
| 229 | 4d88c631901137ba99f44f185d7e69f750983441f4b1f380a2e2eea1c413b28f | sgd:37_00074:2 | first | 2 | False | 0/1 | 0/0 |
| 230 | ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | sgd:37_00074:14 | last | 10 | False | 1/0 | 0/0 |
| 231 | 489ccd10aae70d4f1d8807ff56d9fc298bce1310e2002b6f1f45e22e288126ca | sgd:1_00005:10 | first | 10 | False | 1/1 | 1/0 |
| 231 | eff81dfef3581b10ad7f06e5f412ca7c074e3799cca4972b585367dde69c274f | sgd:1_00092:12 | first | 9 | False | 1/1 | 1/0 |
| 232 | 1cecd665ea97c60c5ffd95a30e349d13459ef73d24cffd767e543e7fd8702f25 | sgd:37_00061:12 | first | 10 | False | 1/1 | 1/0 |
| 252 | a5676e220c6409168a692a5f3a33c6b67da4bcf9b28e1916e987d5c4e3137fa0 | sgd:12_00064:6 | first | 4 | False | 1/1 | 0/0 |
| 252 | 1210843046e3fbd62295e149d7839dcc0c631e7b1ab638aa06e2c4e09b75269d | sgd:12_00074:4 | first | 2 | False | 1/1 | 1/0 |
| 253 | 1ce00a171b3d31c490ed68231a3bb2b3863e93852b14ea5c2a53e6bbb1ea9ba8 | sgd:12_00074:4 | first | 2 | False | 1/1 | 1/0 |
| 254 | 827b90e2ffc8bbffb17bdbe9cc087bfb0a2551149c4f88ddbd29148693d05c91 | sgd:12_00064:6 | first | 4 | False | 1/1 | 0/0 |
| 254 | 2f3dea687ca6541ce0870102b968417d64a06da2e2ef512dd48702a23a9a55e9 | sgd:12_00074:4 | first | 2 | False | 1/1 | 0/0 |
| 255 | 5396715f1ac24063be9897df0a4684b2c6eb2f4688076eead845d974d3b4ed1a | sgd:12_00074:4 | first | 4 | False | 1/1 | 1/0 |
| 256 | 6e5f91269c0661779ae88e468723256b8d40a717f28222b72b5b904d12bb20ed | sgd:12_00074:4 | first | 4 | False | 1/0 | 1/0 |
| 257 | b74f0972910f40efd6b2f1ed7aafd393a4b4e7250353946b4cb3c7315713aa67 | sgd:37_00037:10 | first | 8 | False | 1/1 | 1/0 |
| 258 | bf505ac8ed09ebe67ffeb876890103b80f7c405d7e708df54ae23f3fb76a1bee | sgd:37_00037:10 | first | 8 | False | 1/1 | 1/0 |
| 259 | 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | sgd:1_00000:12 | first | 8 | False | 1/0 | 0/0 |
| 260 | a3e6e40591341578d3d7643678433cac254c631f5ae1790c9e1d45c4c21ae9be | sgd:1_00000:12 | first | 8 | False | 1/1 | 0/0 |
| 261 | 825552f3263e97ece3a6e5cfeb35351c8b5e27ae8f1992ed5d1a166fa6baeee4 | sgd:1_00020:12 | first | 10 | False | 1/1 | 0/0 |
| 261 | eb512e4df1e17f22662d5e0dcc35aac5c8311566fd58a724eda314c1020fa6d5 | sgd:2_00064:12 | first | 10 | False | 1/1 | 1/0 |
| 262 | a38ab2414deeb4b7f80e5498f3cce0a7707b8f4a1552457b51ff6b4108418c86 | sgd:1_00020:12 | first | 10 | False | 1/1 | 0/0 |
| 262 | d228f7d73872a6a5d9bacbdf5d5c7b57d684c44f7d71113c0b4438ed80fd9dfa | sgd:2_00064:12 | first | 10 | False | 1/1 | 0/0 |
| 269 | 5b80d6d2b638297a12be46321468b6ea01bb490b417724f744bf293e6d4fefea | sgd:2_00025:12 | first | 7 | False | 0/0 | 1/0 |
| 271 | 9a1346c21ef3529e59d56036fa913436f31410e2bfbdf73955c443318f5fa6b5 | sgd:2_00025:12 | first | 7 | False | 0/0 | 1/0 |
| 272 | 0a3253dfdbbc1f9a16ec42196320c63c57d2d10d0d8d95f4e843b644c2ff2100 | sgd:1_00055:10 | first | 8 | False | 0/1 | 1/1 |
| 272 | 4449547d3437024e54b8d2f9cce64a0b7fd201bfd9a1fb2d68060bf9e7a821de | sgd:1_00115:12 | first | 7 | False | 0/0 | 1/0 |
| 274 | bfab0a2c6b4ca014a1d3ddd0f84ec2e921e8574360cc10d32e9f46fbfddc310b | sgd:1_00115:12 | first | 1 | False | 0/0 | 1/0 |
| 275 | d769185c3962a0544b840db7f2a9a219f46e86a26d99e8d220014aedfb199414 | sgd:1_00055:8 | first | 6 | False | 0/1 | 1/1 |
| 284 | c2ee4c5f59d81795df46df6c1a5fae824154fcc2fa5d58e773686851deee3271 | sgd:37_00100:8 | first | 6 | False | 1/1 | 1/1 |
| 285 | 69e9015792ca1468d954045b3f0143867d3aa90e86dad0f1eab6fcb0b42efbf0 | sgd:37_00100:8 | first | 6 | False | 1/1 | 1/0 |
| 285 | 535fadd0fefdcbfbadd73ef58d357fecb903c063a5875cb14a117372f5a7a1fe | sgd:37_00108:8 | first | 8 | False | 1/1 | 1/0 |
| 286 | e2aa64d5a36d097a826f4b88fd69dbea82dd34b3c028904cd50dd2fbe497eb6a | sgd:37_00100:8 | first | 6 | False | 1/1 | 1/0 |
| 286 | a57a735b92f321ea2462b6ff1c69c0aa79bd44cf3345b60c75bfb50897f29845 | sgd:37_00108:8 | first | 8 | False | 1/1 | 1/0 |
| 287 | 260231c9ef0bd74e07ef132e9c28f95d47364761a9cdeb1eabb798aefb44d3bb | sgd:1_00002:12 | first | 9 | False | 0/0 | 0/0 |
| 287 | 7c012c7c58a4aeb4b534c6ccff18235fe2e51c37a59010278a5d381333786201 | sgd:1_00045:12 | first | 12 | False | 1/0 | 0/0 |
| 291 | 0cab3ad11d78b5286b7d33e2e6a476083c68af036d1556b43ca162b542a78a51 | sgd:1_00010:12 | first | 3 | False | 0/0 | 1/0 |
| 291 | 15b89d59c13560660cd192b352bd74cfdb6d236c10820559d9994adcc4d6a761 | sgd:1_00070:10 | first | 3 | False | 0/1 | 1/0 |
| 292 | 25d5a7092d1c1301567ec3341c494f0e18bcb8ea98dfacaa445c16b8f7be39f0 | sgd:1_00010:12 | first | 11 | False | 1/1 | 1/0 |
| 292 | 2a9850cfb4496a1ab191389ea001e8d6006f8b8ca616489b9a14270b736273a4 | sgd:1_00070:10 | first | 8 | False | 0/1 | 0/0 |
| 293 | 4fe28c839b3ef562886c4476383e6ce4f31577229cfe0a773adb8bcfba126391 | sgd:1_00010:12 | first | 11 | False | 1/1 | 1/0 |
| 293 | c799bcf6314c0c5322ae7fd5a3c902f277461955736bedcf2231324588c00b11 | sgd:1_00070:10 | first | 8 | False | 0/1 | 1/0 |
| 294 | f86e0241ac21f942c5d6dcfbd9c83c30a83c7e8c68a57acb7faa958352ca9139 | sgd:2_00047:8 | first | 6 | False | 0/1 | 1/0 |
| 297 | 8ad832e9e649f4967a120f18645cb4e54afef10f623c45f82d879cea8e94743c | sgd:37_00013:4 | first | 2 | False | 1/0 | 1/0 |
| 300 | db410138e0952b4ea49fd2279b09275b3dae34b98eedb15e6c268602d4dfbdc6 | sgd:37_00061:12 | first | 8 | False | 0/0 | 1/0 |
| 301 | bc47b2de0c39358600240880a097d975163946720549ad467237c29dac1aa52c | sgd:37_00061:12 | first | 8 | False | 0/0 | 1/0 |
| 302 | 778756cc0ba2685e5dfa2632b552f63573f5f46398c134e01351d3b8e8ccfd42 | sgd:37_00097:6 | first | 4 | False | 0/0 | 0/0 |
| 302 | 778756cc0ba2685e5dfa2632b552f63573f5f46398c134e01351d3b8e8ccfd42 | sgd:37_00097:8 | first | 6 | False | 0/0 | 0/0 |
| 303 | 1c8cc85a699b742c503880bb3cb619069b813b719e2c1d1d12135cf165ffdbc0 | sgd:37_00097:2 | first | 2 | False | 0/0 | 1/0 |
| 304 | e74d0dc2b7ba6a9ab72c6f82887f992e5118e3b8095297f462d31fb03bbbb824 | sgd:37_00097:6 | first | 4 | False | 0/0 | 1/0 |
| 304 | e74d0dc2b7ba6a9ab72c6f82887f992e5118e3b8095297f462d31fb03bbbb824 | sgd:37_00097:8 | first | 6 | False | 0/0 | 0/0 |
| 305 | ad2773f06b90a74e38314bbf276b40dd1b2fc274deb5e62b78af7d0b82b69633 | sgd:37_00097:4 | first | 2 | False | 0/0 | 1/0 |
| 305 | ad2773f06b90a74e38314bbf276b40dd1b2fc274deb5e62b78af7d0b82b69633 | sgd:37_00097:6 | first | 4 | False | 0/0 | 0/0 |
| 320 | e7e9be8e49a1c02f7f4b36f1aff3e40f971d378e926c091733f2e0874fe8f1d3 | sgd:37_00018:4 | first | 2 | False | 1/1 | 1/0 |
| 322 | 6b3b59c9ca493b9e00625315474a8a4aa57e3a195bc9ede6e5f02bf2bbae5bd6 | sgd:37_00039:6 | first | 4 | False | 1/1 | 1/1 |
| 322 | 0664918154c7f7d0474867c9bf67119d916cb2ba3d2d7014d2aa49511951082f | sgd:37_00087:14 | first | 10 | False | 1/1 | 1/1 |
| 323 | 8bb6cc7356c4dde72d48035356808bd12dca83ee9fd05249b9634766609b994a | sgd:37_00039:6 | first | 4 | False | 1/1 | 1/0 |
| 324 | 5fdd4cb04937fa01587840fc010a18f0a419bd058c5f36f75f981bd55e44b23a | sgd:37_00039:6 | first | 4 | False | 1/1 | 0/0 |
| 324 | 2ac2e3737ca46f73ea6f938ef7181ea494794f4e26568e5fdd4d0c8dce2de762 | sgd:37_00087:14 | first | 7 | False | 1/0 | 1/0 |
| 325 | 883e74a42e4962ccfaf9d50f01361435b0779f3a576d7aa6e22a9c486312989a | sgd:37_00039:6 | first | 4 | False | 1/1 | 1/0 |
| 325 | 76ee6ea87d025c862772987a6e6cfa0a9a7a9ce54798f0aa3d01e38f6ea55999 | sgd:37_00087:2 | first | 2 | False | 1/1 | 0/0 |
| 330 | 5f5dd75944f60e9b56e81066f64721840e02123922f55a5a15601bff3f80d5b8 | sgd:37_00045:6 | first | 4 | False | 0/0 | 1/0 |
| 330 | 9baa9baf9a7c975f10ab74cefbf72b3509d5ce151061c588e27502b7fc4b604c | sgd:37_00060:10 | first | 6 | False | 0/0 | 1/0 |
| 340 | 48ee2b7d8b56c6f38b3c98353a77509f9bda481c487af3131cb46ab5c698e890 | sgd:37_00070:4 | first | 2 | False | 0/0 | 0/0 |
| 341 | 71a00f97195b7fab44d75216623db31a88cc13c0157b9bf0dd601b843b28bcfa | sgd:37_00070:10 | first | 8 | False | 1/0 | 0/0 |
| 342 | 8f5d3ea946ae1a15ae01b59fc72c7a6c2b178f4c7f7d2f06c197994409f5ac3b | sgd:37_00070:10 | first | 8 | False | 1/0 | 0/0 |
| 342 | 8f5d3ea946ae1a15ae01b59fc72c7a6c2b178f4c7f7d2f06c197994409f5ac3b | sgd:37_00070:4 | first | 2 | False | 0/0 | 0/0 |
| 343 | c3ecb0307c1200d0d21764f81fefafc97436a349aaa0d6b1875934dc42e9f466 | sgd:37_00070:10 | first | 8 | False | 1/1 | 0/0 |
| 343 | c3ecb0307c1200d0d21764f81fefafc97436a349aaa0d6b1875934dc42e9f466 | sgd:37_00070:4 | first | 2 | False | 0/0 | 0/0 |
| 351 | 894329ffa8523166d04bcf99f8a52bc70d5ba721ec00abd1d11fb158dc15b249 | sgd:37_00026:14 | first | 10 | False | 1/0 | 1/1 |
| 352 | fe4550a61a704b1878670c289f5abb50d4db34892fab08d18cbd97954356800a | sgd:37_00026:14 | first | 10 | False | 1/1 | 1/0 |
| 353 | e46fe9e9d15ad87d17c3d35cc19426170c1a7e73dd0cc1c9292276b56a4312b1 | sgd:2_00016:6 | first | 4 | False | 0/1 | 1/1 |
| 356 | fc328af6671ad3e72b6491c2c6583a11d330001389f5a89749a6ce1b52631567 | sgd:37_00069:16 | first | 5 | False | 1/1 | 0/1 |
| 357 | f4c5d13366ca7f0cf854d9051cf38e1b0009f03e09f7221f2b659d1e73898644 | sgd:37_00069:16 | first | 5 | False | 1/1 | 0/1 |
| 358 | baecdaa457902b06cdb6b233293c3749cb9f55b8f8a86c3a5c2d964ba411a183 | sgd:37_00046:14 | first | 5 | False | 1/1 | 0/0 |
| 359 | fcbd227f3d917219bc4b5a2b181d666134858796e6f7a940999a30d800a26dba | sgd:37_00013:4 | first | 2 | False | 1/0 | 1/0 |
| 363 | 8435cbc69d2735d8a9d0dbd0e4e92ab6c1b9e87f5517336959e0ab92b55c73d0 | sgd:37_00000:12 | first | 7 | False | 0/0 | 0/0 |
| 364 | a2b068402bcccd9434ebdc1f1cd824b22446886935bebbee23f207df07586cec | sgd:37_00000:12 | first | 7 | False | 0/0 | 1/0 |
| 366 | fe32972b44e39473a128971df07919e588e46a06ad1d72f313f55e73d358059e | sgd:37_00000:12 | first | 7 | False | 0/0 | 0/0 |
| 368 | 83890d08a3897b252dcefaf75b1b5374a23cd8b93272325ddf64ee630d5b9414 | sgd:12_00069:10 | first | 4 | False | 1/1 | 0/0 |
| 368 | 83890d08a3897b252dcefaf75b1b5374a23cd8b93272325ddf64ee630d5b9414 | sgd:12_00069:8 | first | 6 | False | 1/1 | 1/0 |
| 368 | bc86464ac5bcf27ed75a2844745f57b58a89effb6287554911cd974da68a5832 | sgd:12_00120:2 | first | 8 | False | 1/1 | 0/0 |
| 375 | d934a952c8c4e487dda4f010489f94ced41e4654ac9b06dfa9178055bfa21c7e | sgd:37_00020:8 | first | 6 | False | 0/0 | 0/0 |
| 376 | 3da74df03ffd2617c0fbae0454f95df9c6bcb2c25af03f875c1ba1f485ba7eae | sgd:37_00123:2 | first | 2 | False | 1/1 | 0/1 |
| 380 | a44a3d05851d078296e810a3079b3059042382fd4ff2e300ba9a4a08b0f2274a | sgd:37_00064:18 | last | 9 | False | 0/1 | 0/0 |
| 380 | a44a3d05851d078296e810a3079b3059042382fd4ff2e300ba9a4a08b0f2274a | sgd:37_00064:4 | first | 2 | False | 1/1 | 1/0 |
| 381 | a4ff8c0b9b54e9cdae5e1d0b4b5263a040ad63450b1d3c15579e64f10c9208f5 | sgd:37_00064:18 | last | 9 | False | 1/0 | 0/0 |
| 381 | a4ff8c0b9b54e9cdae5e1d0b4b5263a040ad63450b1d3c15579e64f10c9208f5 | sgd:37_00064:4 | first | 2 | False | 1/1 | 1/0 |
| 382 | 27731cae5861b2939f8a8dfeb2e6c4326a8eef00e2d3eaed7210b75e19947a3a | sgd:37_00030:10 | first | 4 | False | 1/1 | 1/0 |
| 382 | a4dd561ec1d9a1325f7886a89ef15e21a28575431c4bbc709e373881a9a5944f | sgd:37_00058:10 | first | 8 | False | 1/1 | 0/0 |
| 384 | 9f85b46e4d9ea2c9eda32f748ca86ed66a4873719d67bff0e48d9f3ae609fc48 | sgd:12_00117:2 | first | 1 | False | 1/1 | 1/1 |
| 386 | bc20cd5b16a4124e3fa5512757ae6c3037358baa5ac5ef72613898eefd6d5992 | sgd:12_00117:4 | first | 2 | False | 1/0 | 1/0 |
| 386 | bc20cd5b16a4124e3fa5512757ae6c3037358baa5ac5ef72613898eefd6d5992 | sgd:12_00117:8 | first | 6 | False | 0/0 | 1/1 |
| 391 | ff54c01df0a4c4a41df073cbb17a5f98219a63473b9fabc68436c73b059e182f | sgd:1_00030:12 | last | 1 | False | 0/0 | 0/0 |
| 392 | a9699df4b0c1e8a863941fd778b8a2b7f080223eebdd61bd565972f675d04c75 | sgd:2_00043:0 | first | 2 | False | 1/1 | 1/1 |
| 393 | f286dae5d2d609ab8c46d1b726d2dc989518b740e81c00e4806b71acc3c38ed4 | sgd:2_00043:0 | first | 2 | False | 1/1 | 1/1 |
| 394 | 0f9b53fc8d792de56df9d07d4eecc0b7d2e78e92952abbe5120d18daa48cc2b7 | sgd:1_00017:12 | first | 8 | False | 0/0 | 1/0 |
| 394 | 7df807c30a96b6cce72c5324957b8243eaea610305fdf58934a0791f3ca067fd | sgd:2_00037:12 | first | 7 | False | 0/0 | 0/0 |
| 395 | 15b15d9dc6af569c94828065eeff239a65deadf9de2482b4c7fd29fc7976f07d | sgd:37_00037:10 | first | 8 | False | 0/0 | 1/0 |
| 396 | 295f602c903e7e194a5f239c4685debbff1d611507a66d2c4d10526b69a6e21a | sgd:37_00037:10 | first | 8 | False | 1/1 | 1/0 |
| 398 | 50520dd0d9826e1c56d52d6febce95186ce6a3f9b2a089c105a6e3eb99b8dfec | sgd:37_00037:10 | first | 8 | False | 1/1 | 1/0 |
| 400 | 930b96d84038a9fff3926fb44271a67ef911d11e1c1fb440e2824d4deee56450 | sgd:37_00037:10 | first | 8 | False | 0/0 | 1/0 |
| 402 | 35cc32f3242c2ceadbe8454bb49f48d1be015496e475ff07c8d749625c588350 | sgd:1_00115:12 | first | 1 | False | 1/0 | 1/0 |
| 404 | fc6109fb9f1ea7da355c5fbb4b056e5e9b416563738d1e4e7d2413efe89117cf | sgd:1_00055:10 | first | 8 | False | 1/1 | 0/1 |
| 404 | c129196434ec9952cd9c25c0d3e682e5e27c9dbfbc93442b5b8a69bfe88452d1 | sgd:1_00115:12 | first | 7 | False | 0/0 | 1/0 |
| 406 | fc581ad640cd6ca600ebba001c44b24593ce3abaa2d4c6c5773491461fcde16e | sgd:2_00060:8 | first | 8 | False | 1/0 | 1/0 |
| 407 | 90704f56bdfffae265f523a8f6606af0de00763caf1d2baf2e39d824037bdd94 | sgd:12_00101:4 | first | 2 | False | 1/1 | 1/0 |
| 408 | ff7a0cd45cb4709f222c137f2363869b6ebb38403bd926559feb0b2b9383bf75 | sgd:12_00101:4 | first | 2 | False | 1/1 | 1/0 |
| 408 | 8d14ab8c1c553080c81956fc2dd1a0769bc7def8331cff3083c35fdcbc330956 | sgd:12_00122:6 | first | 4 | False | 0/0 | 0/0 |
| 409 | 781b6bb86bbf3dcd04164f005d9a4481559e2552343201c7e2d72422c15230ea | sgd:1_00078:8 | first | 8 | False | 1/1 | 0/0 |
| 410 | 22cc2e4ed7cdc31819e3d71a4dfddd9d4d2f3336a0848109727c3491ba711fe2 | sgd:1_00117:12 | first | 12 | False | 1/1 | 1/0 |
| 410 | b1a281611213df258431430e5d5215706704cf6f4f646c447b280c4ecc8497b1 | sgd:2_00017:10 | first | 8 | False | 0/0 | 0/0 |
| 411 | 66584cb96d37472191ffe965cf1a97c5e8f29aaca7846c1d52e774963c788f00 | sgd:1_00117:12 | first | 3 | False | 1/1 | 1/0 |
| 413 | 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | sgd:37_00012:4 | first | 2 | False | 1/1 | 1/0 |
| 413 | f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | sgd:37_00052:12 | first | 10 | False | 1/1 | 1/1 |
| 414 | 8bb8fdca4a142c031eeeed2afc83105c84ce86df83173d7ca65b24696189b5a8 | sgd:37_00012:4 | first | 2 | False | 1/1 | 1/0 |
| 414 | a48b7e5b394b5f6c3c7cd823488b34cccfe01d92c3832486e7b2d853196e90bd | sgd:37_00052:12 | first | 10 | False | 1/1 | 1/1 |
| 416 | 2f28b0e2bdc11c404ea72823fde2f2ecb8b9e7834f9dbf33db403b75b6cc96f2 | sgd:1_00109:2 | first | 10 | False | 1/0 | 1/0 |
| 416 | 2f28b0e2bdc11c404ea72823fde2f2ecb8b9e7834f9dbf33db403b75b6cc96f2 | sgd:1_00109:4 | first | 8 | False | 1/1 | 0/0 |
| 416 | ab49edda1d0b280ff070bf6eb1e1aaaf7592e207738b4ea0d6facd71e3f2227f | sgd:2_00069:0 | first | 10 | False | 0/0 | 0/0 |
| 416 | ab49edda1d0b280ff070bf6eb1e1aaaf7592e207738b4ea0d6facd71e3f2227f | sgd:2_00069:2 | first | 8 | False | 1/1 | 0/0 |
| 417 | 35f580a5e5d75dbb86c5c1446406270c72d31491dc7608b8eab06e74b381cc4a | sgd:2_00069:10 | first | 10 | False | 1/1 | 0/0 |
| 418 | 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | sgd:37_00104:8 | first | 6 | False | 0/1 | 1/0 |
| 421 | 8d0b2377c5f1747b8d8f0b6da9ff715b377a3bb4e24cb3584f74b78db884c873 | sgd:37_00009:10 | first | 8 | False | 0/0 | 1/0 |
| 421 | 75bb332c49807b8efd4df61fa37fb891cac85061eb76ef8b31a1009e76570669 | sgd:37_00083:12 | first | 10 | False | 1/1 | 1/0 |
| 422 | f617a75917c9471fdeddc55ea97852a1fd3365654f49c60ad114598e4e525fd5 | sgd:37_00009:10 | first | 8 | False | 0/0 | 1/0 |
| 422 | 7824e47bc440dd132d205d9359b3a6e1372a77c6168002d73ee5eea3a61b0698 | sgd:37_00083:12 | first | 10 | False | 1/1 | 1/0 |
| 423 | ec7e8fe684276d3f4b42048499d54c5d7c06de1060135ddf1c5b0e072cdea348 | sgd:37_00009:10 | first | 8 | False | 0/0 | 1/0 |
| 423 | 8b00baa21e14b2f4a417b3373d7f784324ddbe53b4a2b28000333b4e44a89e8f | sgd:37_00083:12 | first | 10 | False | 1/1 | 1/0 |
| 431 | 106665f927bd38dd2bc349e94511e233ef157032c4f018e6eadb317d2e1c7c1a | sgd:2_00005:10 | first | 10 | False | 1/1 | 0/0 |
| 432 | 27ef68740a3ba2c3a2445d5cd97bfaf841b67fec1de62ba3c20b79e543f4f291 | sgd:2_00005:12 | first | 12 | False | 1/1 | 0/0 |
| 443 | 62b5bb5b15a0e45e9bf49d581d6243c1390a319bcca377e35e800a0c4c52b2d3 | sgd:12_00117:2 | first | 6 | False | 1/1 | 1/1 |
| 444 | 298e2d4993ca3489931a0a2dcefaa00f0df8771061512641192687dd1d3d4a5c | sgd:37_00067:10 | first | 8 | False | 0/1 | 0/0 |
| 445 | da80ffcebe4fb000747a3ce6818668c8bba0f0f7d66ff751cf6b712559f7fb40 | sgd:37_00007:6 | first | 4 | False | 1/1 | 0/0 |
| 445 | bacd20f47a274dd14bb1e40756a81ef4132e8902747e0832a63f568da20bf40d | sgd:37_00067:10 | first | 8 | False | 0/1 | 0/0 |
| 449 | 18ee149bbcd9fba5ca0664fe9b79046d919140c37b36e8b5915f9b4aae3278e1 | sgd:37_00111:6 | first | 4 | False | 0/0 | 0/0 |
| 450 | 4dd77a3421e9dcd56c61830e104ab5d2fc1f88780ce322d6980b54020eced885 | sgd:37_00111:6 | first | 4 | False | 0/0 | 0/0 |
| 451 | 9e621f0e52342ec1aa4973c27f33ae4f35fd3512942c0e4a55ee95f229e56aae | sgd:37_00111:6 | first | 4 | False | 0/0 | 0/0 |
| 452 | a48732e18974d0304a00921280f81b09065ca22900574476d4286d88f3fbbe6e | sgd:37_00111:6 | first | 4 | False | 0/0 | 0/0 |
| 454 | 156d47802b12428ad21afb919885a2ad02524e179e0385cf367e4fd048abe6ec | sgd:37_00074:14 | last | 10 | False | 1/1 | 0/0 |
| 455 | 67bb4c74f0927ba582d31fcad2a2752bab93b5af1165c361f63d320f4b478ebd | sgd:37_00074:14 | last | 10 | False | 1/1 | 0/0 |
| 455 | 67bb4c74f0927ba582d31fcad2a2752bab93b5af1165c361f63d320f4b478ebd | sgd:37_00074:2 | first | 2 | False | 1/1 | 0/0 |
| 456 | 7789eeafbbe9f4312539349f5959ce9cfdc935d3d1bf59fa3e54af681d09e511 | sgd:1_00084:14 | last | 3 | False | 1/0 | 0/0 |
| 458 | 279f0fa42fa1d590b0d2b09fd6ecdce66cfaa62335b223e118e0be60d8003d96 | sgd:37_00031:12 | first | 10 | False | 1/1 | 1/0 |
| 459 | d9e734c99ec982d27f3cbb9d8dc73c68b154a5ef47b63a25bbd88af35180eb13 | sgd:37_00034:8 | first | 4 | False | 0/0 | 1/0 |
| 461 | 46856b27ff85667ae177fb60d9fbb8d944d51704153c4954833619d8a4feba5c | sgd:37_00031:12 | first | 10 | False | 1/1 | 1/1 |
| 461 | 46856b27ff85667ae177fb60d9fbb8d944d51704153c4954833619d8a4feba5c | sgd:37_00031:4 | first | 2 | False | 1/1 | 1/0 |
| 462 | 5af36ce9f9f4b726621c045a1c9320eaf37477eb59fbf3e796f801b95695a436 | sgd:37_00031:12 | first | 10 | False | 1/1 | 1/0 |
| 462 | 5af36ce9f9f4b726621c045a1c9320eaf37477eb59fbf3e796f801b95695a436 | sgd:37_00031:4 | first | 2 | False | 1/1 | 1/0 |
| 463 | a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | sgd:37_00031:12 | first | 10 | False | 1/1 | 1/1 |
| 464 | d6d8fed9a0a8ffeabad2b9a290e1ae7f6c4e044b370c87943666cf67a6ce936e | sgd:37_00031:4 | first | 2 | False | 1/1 | 1/0 |
| 465 | 09b2132ef4008d7c5bb62a7569304152974da9a94c4d19ba9459160894569c1d | sgd:37_00096:10 | first | 10 | False | 0/1 | 0/0 |
| 465 | 09b2132ef4008d7c5bb62a7569304152974da9a94c4d19ba9459160894569c1d | sgd:37_00096:2 | first | 2 | False | 1/1 | 0/0 |
| 466 | 0af48455cd8ac938799d4c655f7b21e304a066447b247ebc2e5815d365c630de | sgd:37_00096:0 | first | 2 | False | 0/0 | 0/0 |
| 468 | ca61a226ac71fc08a32138d476dc3980473afc188184750e7e6150310841be6a | sgd:37_00068:16 | first | 5 | False | 0/0 | 0/0 |
| 468 | 57feaee47e95dc6014299fc440b66fc7fc0da0131ed0daaa916638ef6c7b849e | sgd:37_00096:0 | first | 2 | False | 0/0 | 1/0 |
| 469 | 70ff09096457e4ed46674fb599271c998149dd8625f32dfaa7c6175cbeda9a7a | sgd:37_00096:10 | first | 10 | False | 1/1 | 0/0 |
| 469 | 70ff09096457e4ed46674fb599271c998149dd8625f32dfaa7c6175cbeda9a7a | sgd:37_00096:2 | first | 2 | False | 1/1 | 0/0 |
| 470 | 78b5eae5b7e62701c63c5eb611c67e36435d65efe6adcc652962b28cb5474c80 | sgd:37_00096:10 | first | 10 | False | 0/1 | 0/0 |
| 470 | 78b5eae5b7e62701c63c5eb611c67e36435d65efe6adcc652962b28cb5474c80 | sgd:37_00096:2 | first | 2 | False | 1/1 | 0/0 |
| 476 | ab2a4735711f347bfdc334eb880e823f5bac41c1753c49a26fcd84d1f004caef | sgd:12_00025:2 | first | 2 | False | 1/1 | 1/0 |
| 479 | 2994715e0bcf68b7aeb292271470c6e31daa02880120e1775a37418d896bc89a | sgd:37_00006:10 | first | 8 | False | 1/0 | 1/0 |
| 479 | b9e61947376c09007f3d6066d1d14700f489a87515e8ce4d20ec82b18281fd86 | sgd:37_00057:8 | first | 6 | False | 1/1 | 1/0 |
| 480 | 1b7730a4e4dfd662898f6ceacf4e4ce4fee850cd7a78354698d6d8fdec2dee2b | sgd:37_00059:12 | first | 10 | False | 1/1 | 1/0 |
| 480 | 17538672d2b1b9eb19fae63633648024a589c600f5ecb769e04a19ff75609f35 | sgd:37_00093:2 | first | 4 | False | 1/0 | 1/0 |
| 481 | d0a7f491769ce101b70dca8a2cc27d441f4138bc550c1b03b962791730fdf58c | sgd:37_00059:12 | first | 10 | False | 1/1 | 0/0 |
| 482 | 5a4530dd921ca16dc7644fa3ebe1c822843d09f726b274fbbed6ac85c78b2b04 | sgd:37_00093:6 | first | 4 | False | 0/0 | 1/0 |
| 484 | 4d6749975d36e8f649e3a7f00ef760cba196f2bb9f32106931b303478f6c6d84 | sgd:2_00019:10 | first | 8 | False | 0/1 | 0/0 |
| 484 | 4d6749975d36e8f649e3a7f00ef760cba196f2bb9f32106931b303478f6c6d84 | sgd:2_00019:4 | first | 2 | False | 0/1 | 1/0 |
| 485 | 069e9a45856e1f5020f4a16ba916731da2c23a40340513f3bc39d700fe857ec5 | sgd:37_00016:10 | first | 8 | False | 1/1 | 0/1 |
| 486 | 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | sgd:37_00016:10 | first | 8 | False | 0/0 | 0/0 |
| 486 | 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | sgd:37_00105:10 | first | 8 | False | 0/0 | 0/0 |
| 486 | 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | sgd:37_00105:4 | first | 2 | False | 1/0 | 1/0 |
| 487 | 93f8a5d514aa483fc269909480b988b1714db306ad4313ef384a212edbfad8de | sgd:37_00016:10 | first | 8 | False | 0/0 | 0/0 |
| 487 | 442dbcf24882c4c9a4afbaa0282db59ddb49690fa7e5341ff073af8d0c97c712 | sgd:37_00105:10 | first | 8 | False | 0/0 | 0/0 |
| 487 | 442dbcf24882c4c9a4afbaa0282db59ddb49690fa7e5341ff073af8d0c97c712 | sgd:37_00105:4 | first | 2 | False | 1/0 | 1/0 |
| 491 | c0f11bbf0e747520233a89271172bd8c849c36ab6ac790e0d4c73681dc956808 | sgd:37_00118:0 | first | 4 | False | 1/0 | 0/0 |
| 493 | 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | sgd:12_00105:10 | first | 8 | False | 0/0 | 1/0 |
| 493 | 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | sgd:12_00105:8 | first | 6 | False | 0/0 | 1/0 |
| 494 | a575f845740ffcf1e8b2a0de99179a2d2a8c0ca7053bbdb20abe621503880734 | sgd:12_00105:2 | first | 5 | False | 0/0 | 1/0 |
| 502 | 31ee2e011c34e24cbf9b30b2c5afe9e81b0d76c498a062f0fc8fafd8c73eab35 | sgd:37_00097:4 | first | 2 | False | 1/0 | 1/0 |
| 502 | 31ee2e011c34e24cbf9b30b2c5afe9e81b0d76c498a062f0fc8fafd8c73eab35 | sgd:37_00097:6 | first | 4 | False | 0/0 | 1/0 |
| 503 | 62884f7e478223cdeba3dbea86c5f547c810afbdf4e39651ea0c348c44a3cbc1 | sgd:37_00097:2 | first | 2 | False | 0/0 | 1/0 |
| 508 | 3ed1a8cf0c18860325b82f679ee7b906990c8d784c0acd7f04073148f170c38a | sgd:37_00000:12 | first | 8 | False | 0/0 | 1/0 |
| 509 | 5c626d7ebe916c80f033a7cc90f86a04125d75e0e1b65a8efa0a58c1c88c5a4c | sgd:37_00000:12 | first | 8 | False | 0/0 | 1/0 |
| 510 | de0e1af42685a0ac8b49cfd5b177acba95e4228680101e105e33cfe2a5d22278 | sgd:37_00000:12 | first | 7 | False | 0/0 | 0/0 |
| 511 | f90dbfe4b4abd0f9c79bf68c601acd7164c15f2e8d14f2e064bf4b4f09c7568b | sgd:37_00045:6 | first | 4 | False | 0/0 | 1/0 |
| 511 | 03e68bd4cd5c50903a8996bf342262fc73f3ddc4bfa9b6dc14ee2642af521a39 | sgd:37_00060:10 | first | 6 | False | 0/0 | 1/0 |
| 523 | e3da0bb00880e484a0f2c97763f79febfe099d64c40340f5a9784f152f449838 | sgd:1_00090:10 | first | 8 | False | 0/0 | 0/1 |
| 523 | f4d99e6fb1001926b4acea5e4567d9fd3d0af44d4d06508cdddc163c5be05d91 | sgd:2_00055:14 | first | 12 | False | 0/0 | 0/0 |
| 539 | 935feebf00c708cfcd0b657b5512d4f6f8a3587ee75c1b63a31c87e1e2c13618 | sgd:1_00099:12 | first | 10 | False | 1/1 | 0/0 |
| 541 | 47b5992f8751212e73b9ae1e74caee544195c923ac9f92f824ffdbe1612812a2 | sgd:37_00006:10 | first | 8 | False | 1/1 | 1/0 |
| 541 | 3e3e376dae0750f96738aceaebdb047a100b28916b02eb3de43826791667e642 | sgd:37_00057:8 | first | 6 | False | 1/1 | 1/0 |
| 542 | c18126d1d70ad5131889d2a235607f7426ddd149332ac1cd31b67b21d754432f | sgd:37_00006:10 | first | 8 | False | 1/1 | 1/0 |
| 542 | 411c6fa55948961c3461bcafcbcdf5f85ed2369468c2193e780fd08a0fe38681 | sgd:37_00057:8 | first | 6 | False | 1/1 | 1/0 |
| 543 | 92eea77c078119737b466c8bf3dd6b64307e25a4b68879ac48ad87715d3826f8 | sgd:37_00006:10 | first | 8 | False | 1/1 | 1/0 |
| 543 | 5ef5e9bfde611c5096124e19d9e1398ca48f5bffc40872e0cbd70799eacd4874 | sgd:37_00057:8 | first | 6 | False | 1/1 | 1/0 |
| 544 | 179fb5821613d2b6b99d3d43ff1cc9e4aa12ccafb9882176d704866b7349c4a0 | sgd:1_00122:10 | first | 10 | False | 1/0 | 0/0 |
| 546 | 62095cb259b3251fb411a3e4072b1dd950452fb79578a3bd77a7268bf3b11a7d | sgd:2_00015:10 | first | 8 | False | 1/1 | 1/0 |
| 551 | 05b2342be0829f5f1831f93a7792d45e752ec19e6e1c84f57bdb4435415d82f1 | sgd:37_00018:4 | first | 2 | False | 1/1 | 1/0 |
| 560 | 20ce4643b4b8fb668144c3c403f5c7e20a46ec007c2e4df57e74f568fc98e457 | sgd:37_00007:6 | first | 4 | False | 0/1 | 1/0 |
| 561 | 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | sgd:37_00067:10 | first | 8 | False | 0/1 | 0/0 |
| 563 | ced0ec4fd084ffd3fff9da99ec76b929f93bdd5c945df0b3749550ee72342d9f | sgd:37_00007:6 | first | 4 | False | 1/1 | 0/0 |
| 563 | df0116267ae2a7b11b31910881f6812d3d3eb20e5f977c7e9665d5629a864bcb | sgd:37_00067:10 | first | 8 | False | 0/1 | 0/0 |
| 564 | 25c9327adbeef06cbce93213b80b0fa4c26dbc6ff5635cd551bad319325b6320 | sgd:37_00117:2 | first | 2 | False | 0/0 | 0/0 |
| 565 | f33f276514ec8697829c4b62910412b1b27dc0a16e384fd7250e6e71ae000ae9 | sgd:37_00094:8 | first | 6 | False | 1/1 | 1/0 |
| 566 | 185b959ce2e9abb8fce10d9552180c1408f1daa28145dbce1f86931cb94f015d | sgd:2_00066:8 | first | 5 | False | 1/1 | 1/0 |
| 567 | def00ebe8bb48ccd809f1f073620c586eb70396cdd07e3f87b4b7904e30b1079 | sgd:2_00073:14 | last | 1 | False | 1/0 | 1/0 |
| 568 | 215bf618217fe57d4da35f03a73089d5ea989ecb7fef4781d0b4c01e0eb76944 | sgd:2_00066:6 | first | 3 | False | 1/0 | 1/0 |
| 569 | e76fcc5906d830abbfb77f184a84b92048352d1aa72d0a15a47b9067998a1ee7 | sgd:2_00073:14 | last | 1 | False | 1/1 | 1/0 |
| 570 | 695f1d320f746dced3e23ea8e5dac0f224bd95849f2cccca5b7bc0180bf485b3 | sgd:2_00059:14 | first | 12 | False | 1/1 | 1/0 |
| 571 | d346d3faf46644fdc16313ce6c8fe6541431eb6ed24bfc169a3d374c47ccce41 | sgd:1_00011:16 | last | 3 | False | 0/0 | 0/0 |
| 573 | 32464ada19d105d1b557356a9159a3b657589f19e78121d3cddc69e0e90fe4e9 | sgd:1_00020:12 | first | 10 | False | 0/0 | 1/0 |
| 574 | 768df0d0aae5fc31dd104a91c745440a2d7ba16119f8cdcafdf83c0f7b82c3b6 | sgd:1_00020:12 | first | 10 | False | 0/0 | 1/0 |
| 575 | f648ded5c38d5390181efc574eebe42ac0863ff309b8b58230ba97b0776b20a1 | sgd:1_00020:12 | first | 10 | False | 1/1 | 0/0 |
| 575 | a4d617853af3702186d4b6114b2f8fd2f9d3d0c166efd98f12368992393f7c08 | sgd:2_00064:12 | first | 10 | False | 1/1 | 1/0 |
| 576 | ee17b690510697e21af0fbb97664bef3d021ab48e0cfb639c1f2e9ac23c0a986 | sgd:1_00020:12 | first | 10 | False | 0/1 | 1/0 |
| 580 | 6af2b270a92f6d557a11d8c05741d5167c3495b163ee650d2ec2b6babb9f9503 | sgd:37_00017:12 | first | 7 | False | 1/1 | 1/1 |
| 580 | fdc7b5e7c94054621b2316ffe5791db0d61f07476313269fbcaa6a6f6a51978e | sgd:37_00047:14 | first | 12 | False | 1/1 | 0/0 |
| 583 | be0d9c2fb9b5af637c967bf153776bed9ecad111d6c13699426aad8d4b7812f8 | sgd:37_00017:12 | first | 7 | False | 1/1 | 1/0 |
| 583 | be0d9c2fb9b5af637c967bf153776bed9ecad111d6c13699426aad8d4b7812f8 | sgd:37_00017:2 | first | 2 | False | 1/1 | 1/0 |
| 583 | cade4088610ffb9d7c6ce3c63176dd46906171d7f69deb01eea5ead228331f5e | sgd:37_00047:14 | first | 12 | False | 1/1 | 0/0 |
| 584 | df2da55849232207b68b56bc006f2a24aa59b41726ce3f3e6ce8418d446d180f | sgd:37_00017:12 | first | 7 | False | 1/1 | 1/0 |
| 584 | df2da55849232207b68b56bc006f2a24aa59b41726ce3f3e6ce8418d446d180f | sgd:37_00017:2 | first | 2 | False | 1/1 | 1/0 |
| 584 | e15394bd9d9e8874a1010faa3061d6c07c3327cc9b659ef792544a208390542b | sgd:37_00047:14 | first | 12 | False | 1/1 | 0/0 |
| 587 | cba7564681abb170d452a288ba934148e21f7217e2e3640f0a9ee3354eabee8f | sgd:2_00047:8 | first | 1 | False | 0/0 | 1/0 |
| 591 | 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | sgd:1_00044:2 | first | 2 | False | 0/0 | 1/1 |
| 592 | 9eb1dbd55b2ddf39d8f6f1fcc666c154964cbf2e39d25a9d82aa57734c4bc244 | sgd:1_00044:13 | first | 11 | True | 0/0 | 0/1 |
| 592 | 9eb1dbd55b2ddf39d8f6f1fcc666c154964cbf2e39d25a9d82aa57734c4bc244 | sgd:1_00044:14 | first | 12 | False | 1/1 | 1/0 |
| 592 | 9eb1dbd55b2ddf39d8f6f1fcc666c154964cbf2e39d25a9d82aa57734c4bc244 | sgd:1_00044:4 | first | 2 | False | 1/1 | 0/0 |
| 593 | ac151bdb869559ab0be895feff8e4315538803b735d6224186b5cf39f2c415f2 | sgd:37_00010:12 | first | 7 | False | 0/0 | 1/0 |
| 594 | 2e4a739d4a7ed5d2fa61f6e6cacdd027a882f767b5279d0140d0e2451dec702e | sgd:37_00068:16 | first | 5 | False | 0/0 | 0/0 |
| 594 | b5147ebdc8bf9c38600aa40ec1267fa527c0fe851be55f0f0dbb531c601b105e | sgd:37_00096:0 | first | 2 | False | 0/0 | 0/0 |
| 595 | fe71a4c9ea4742271d4934334a71989be8746fb3fda9f0eb26915c17ac96ad8b | sgd:37_00096:10 | first | 10 | False | 1/1 | 0/0 |
| 595 | fe71a4c9ea4742271d4934334a71989be8746fb3fda9f0eb26915c17ac96ad8b | sgd:37_00096:2 | first | 2 | False | 1/1 | 0/0 |
| 596 | 34915682e1a15146a4e7a67b5e1921642770e431a0ec81683f93c3c153e3a4bf | sgd:37_00002:18 | first | 9 | False | 0/0 | 1/0 |
| 597 | 15653fe527fa02e2d07af1a67974cd877c7cc6611644ba7d57e890c15ffb30cf | sgd:12_00101:4 | first | 2 | False | 1/1 | 1/0 |
| 598 | 6b65d5ad60a974b2a70d41e7ea8628e9834bd375f8b248530a34b00cc4eeb233 | sgd:12_00101:4 | first | 2 | False | 1/1 | 1/0 |
| 598 | 99a023576680f928cf6c50f5e295f43723279c483321cbfbd80cc96ee15c5b53 | sgd:12_00122:6 | first | 4 | False | 1/0 | 1/0 |
| 599 | 1c15e1e9df7639dc024b588fe69bc330ee1929bea1083054ab5040690256cb52 | sgd:37_00079:10 | first | 8 | False | 1/1 | 1/0 |
| 601 | 49b4029962b18dbb8751e74659c614f0820de31a8c7d1a71ff305199897e78d8 | sgd:37_00012:4 | first | 2 | False | 1/1 | 1/0 |
| 601 | 262d4fea2f29e10d4a7c3c0b21419379e4618b45e64bd59f412af2f776d75b25 | sgd:37_00052:12 | first | 10 | False | 1/1 | 1/1 |
| 602 | bd64fb259492d46a6b416ec22e312b7288f2ee689996028c591b3d784328b872 | sgd:37_00012:4 | first | 2 | False | 1/1 | 1/0 |
| 602 | 34a845c5b7e30e36f3c027fb6d1a671f1938beade21b584a1f81ee5c46551ea1 | sgd:37_00052:12 | first | 10 | False | 1/1 | 1/1 |
| 610 | 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | sgd:1_00017:12 | first | 8 | False | 0/0 | 1/0 |
| 610 | 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | sgd:2_00037:12 | first | 7 | False | 0/0 | 0/0 |
| 611 | 1946290384ade6e51b6d048d71494777166908768dd006195eb8a8125e322f34 | sgd:2_00037:12 | first | 8 | False | 0/0 | 1/0 |
| 612 | 67da21437cedb68d54619d949fc36ff2267ca98e88e06b9d9f80749be9e6530f | sgd:2_00037:12 | first | 8 | False | 0/0 | 1/0 |
| 613 | fe2fe60b7aba8d0c523ce8f288aeb3ad73a0a62434a680a91c114cda225b96af | sgd:1_00017:2 | first | 10 | False | 1/1 | 1/0 |
| 613 | fe2fe60b7aba8d0c523ce8f288aeb3ad73a0a62434a680a91c114cda225b96af | sgd:1_00017:4 | first | 8 | False | 1/0 | 1/0 |
| 613 | 7df214a6ca6dbd23f3e6d378246738b1bd725a4f433b6f28a761c8384739521f | sgd:2_00037:2 | first | 10 | False | 1/1 | 1/1 |
| 613 | 7df214a6ca6dbd23f3e6d378246738b1bd725a4f433b6f28a761c8384739521f | sgd:2_00037:4 | first | 8 | False | 1/1 | 0/0 |
| 615 | 4ecfad840c841d185f73778ace20e38647751c37a81a73f8ca63175b45aaab38 | sgd:37_00069:16 | first | 5 | False | 1/1 | 0/0 |
| 615 | 4ecfad840c841d185f73778ace20e38647751c37a81a73f8ca63175b45aaab38 | sgd:37_00069:6 | first | 4 | False | 0/0 | 0/0 |
| 617 | b64a9c639a0f0d75fc98a72302809fc6e1d7deaa6a8cdec0303f0497864d25f0 | sgd:37_00069:16 | first | 5 | False | 1/1 | 0/0 |
| 624 | 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | sgd:12_00118:2 | first | 2 | False | 0/0 | 1/0 |
| 624 | 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | sgd:12_00118:6 | first | 6 | False | 0/0 | 1/0 |
| 624 | 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | sgd:12_00121:0 | first | 2 | False | 0/0 | 1/0 |
| 625 | 68bea9aa2dbfa49db46a7860c907d1fac21061ac1b78a3af12d7bcbbc8c3963e | sgd:12_00118:2 | first | 2 | False | 0/0 | 1/0 |
| 625 | 68bea9aa2dbfa49db46a7860c907d1fac21061ac1b78a3af12d7bcbbc8c3963e | sgd:12_00118:6 | first | 6 | False | 0/1 | 1/0 |
| 625 | 43e62ef59cd56d6db8e2894367259ae8e893ad2a59c6655d84be9dd923fa1327 | sgd:12_00121:0 | first | 2 | False | 1/0 | 1/0 |
| 626 | 998d07f64cea3de7c1ee63551a2283b51736c60ec9ad23e261f14082da102f0e | sgd:12_00118:2 | first | 2 | False | 0/0 | 1/0 |
| 626 | 998d07f64cea3de7c1ee63551a2283b51736c60ec9ad23e261f14082da102f0e | sgd:12_00118:6 | first | 6 | False | 0/1 | 1/0 |
| 626 | 79de457ad7c2276901e1d2282f43313a997b1f5d640f1f747668f5670d050443 | sgd:12_00121:0 | first | 2 | False | 1/0 | 1/0 |
| 629 | 13d9fc6f9c3f8fcf010c8423c692e4a8d0629879d50aa4ea2121ba1c30e2354b | sgd:1_00010:12 | first | 3 | False | 0/0 | 1/0 |
| 629 | 103fccdf51ed1f26a974f74d736364defaa3207fa59fff2e5f63f91e9e146469 | sgd:1_00070:10 | first | 3 | False | 0/1 | 1/0 |
| 634 | e989be9fd4204a9db6b9ffee4723fb76209c0e2586be99bfee70dd3588692e8a | sgd:37_00112:0 | first | 4 | False | 0/1 | 0/0 |
| 634 | e72d1f02bb90d4697ab61796d3e9bb2ad95436858882a4b6fd22c35909ba341d | sgd:37_00127:10 | first | 8 | False | 0/0 | 0/0 |
| 635 | 30d9faf28cab579a348c7821c3b4cce73e478372f4020b11275b7e8450d4e790 | sgd:37_00039:6 | first | 4 | False | 1/1 | 1/1 |
| 635 | 66f318fc39c311adba7889ff46f0bf2b5c657799e972cc5609a813207605985c | sgd:37_00087:14 | first | 10 | False | 1/1 | 1/1 |
| 635 | 66f318fc39c311adba7889ff46f0bf2b5c657799e972cc5609a813207605985c | sgd:37_00087:6 | first | 2 | False | 1/0 | 1/0 |
| 636 | bd214571ad192cfdcb8ef334064cd4729d8ad087ce27b8d9fffeffcbb53814dc | sgd:37_00087:6 | first | 2 | False | 1/0 | 1/0 |
| 637 | ab9565c14de1ae22297e732be2646cc6dcf8bb59ad60b4d71d1d22184ac46949 | sgd:37_00087:6 | first | 4 | False | 1/0 | 1/0 |
| 638 | dd080bb3d290a67731848f0b449d64670340a5c7e5cee5e7d3887571e6e25b2a | sgd:37_00039:6 | first | 4 | False | 0/1 | 1/0 |
| 638 | ead86d1138c88a55301e8334536414e2a903a956bd2b3a4cfd71bf82a5f7b241 | sgd:37_00087:14 | first | 7 | False | 0/0 | 1/0 |
| 639 | c413ce6b923f0d6190f81c2f6ffe69eea22c90c2dda53101f1fc68d1fbd3e431 | sgd:37_00104:8 | first | 6 | False | 0/0 | 0/0 |
| 640 | b2ebf25cd17f8615dc324e510f62cbe6d7ce92662db6af8cd1c17f839f29f0dd | sgd:37_00104:8 | first | 6 | False | 0/0 | 0/0 |
| 642 | cbd9789938ac81debbea2005e63be6b39f5bdfdf12e0b8377d39d24d3d4b201c | sgd:37_00104:8 | first | 6 | False | 0/1 | 1/0 |

## Position controls

| Group | N | e8 first | e8 last | f1 first | f1 last |
| --- | --- | --- | --- | --- | --- |
| Always shared | 1202 | 611 | 613 | 913 | 798 |
| Always separate | 103 | 77 | 80 | 14 | 19 |
| Shared only when first | 407 | 232 | 232 | 248 | 42 |
| Shared only when last | 13 | 4 | 8 | 0 | 4 |

For items that share a window only when the target comes first, compare their first-minus-last retention to that of other always-shared nonliteral IDs in the very same request with the same support flag. The stricter comparison also matches exact distance to the nearest literal. Controls may recur. Each switcher has equal weight except in the final column, which first averages by source family. A common additive position effect cancels. Differential sensitivity to position, local context and subjects can remain. These differences are descriptive.

| Control | Model | Switchers | Families | Flip difference | Stable difference | Difference of differences | Family mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| All gaps | e8 | 163 | 58 | 0.0736 | 0.0491 | 0.0245 | -0.0061 |
| All gaps | f1 | 163 | 58 | 0.4663 | 0.0429 | 0.4233 | 0.3799 |
| Matched gap | e8 | 17 | 8 | 0.1765 | -0.1176 | 0.2941 | 0.3125 |
| Matched gap | f1 | 17 | 8 | 0.8824 | 0.0588 | 0.8235 | 0.7188 |
