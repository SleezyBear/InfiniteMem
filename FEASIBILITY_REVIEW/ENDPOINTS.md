# Failure accounting on the frozen panel

Each row has 144 requests. The published E and C columns are exact and complete after admission. Missing means no accepted option is contained. Core means at least one ID common to every acceptable set is absent. Neg means at least one explicit verified exclusion was delivered. U is outside both the positive union and the explicit exclusions. Alt counts requests carrying another recorded option member outside the closest witness.

Both means missing and any addition beyond that witness. Miss only, both, add only and E are disjoint. A refusal is an empty failed delivery, never credited. U alone means deleting just U would leave exactly one accepted set. Known pass, E fail means some complete option was delivered with zero explicit exclusions and exactness still failed. This looser definition can include redundant alternative members. If option-specific alternative negatives are enforced use U alone. Ignore U is the optimistic exact total from dropping U after normal delivery, without reversing any refusal. It is not a published metric. Counts are requests except the last two columns, which count message occurrences.

## characters

| Arm | E | C | Missing | Core | Neg | Any U | Alt | U alone | Both | Known pass, E fail | Miss only | Add only | Refusal | Ignore U | Raw U IDs | Delivered U IDs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| e8 | 43 | 98 | 46 | 42 | 50 | 55 | 1 | 16 | 18 | 17 | 28 | 55 | 2 | 59 | 322 | 229 |
| f1 | 51 | 96 | 48 | 44 | 21 | 55 | 3 | 28 | 27 | 31 | 21 | 45 | 2 | 79 | 257 | 193 |
| C8629 | 62 | 96 | 48 | 43 | 11 | 65 | 0 | 30 | 36 | 30 | 12 | 34 | 2 | 92 | 273 | 204 |
| B8629 | 61 | 91 | 53 | 47 | 14 | 41 | 1 | 23 | 21 | 24 | 32 | 30 | 2 | 84 | 235 | 152 |
| N8629 | 61 | 82 | 62 | 56 | 2 | 39 | 0 | 19 | 19 | 19 | 43 | 21 | 2 | 80 | 206 | 132 |
| C16391 | 63 | 92 | 52 | 47 | 5 | 50 | 0 | 26 | 26 | 26 | 26 | 29 | 2 | 89 | 250 | 167 |
| B16391 | 63 | 119 | 25 | 22 | 37 | 63 | 0 | 32 | 17 | 32 | 8 | 56 | 2 | 95 | 310 | 220 |
| N16391 | 62 | 91 | 53 | 49 | 5 | 47 | 0 | 26 | 23 | 26 | 30 | 29 | 2 | 88 | 237 | 153 |

## matched-tokens

| Arm | E | C | Missing | Core | Neg | Any U | Alt | U alone | Both | Known pass, E fail | Miss only | Add only | Refusal | Ignore U | Raw U IDs | Delivered U IDs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| e8 | 43 | 100 | 44 | 40 | 50 | 57 | 2 | 17 | 18 | 19 | 26 | 57 | 0 | 60 | 322 | 322 |
| f1 | 51 | 97 | 47 | 43 | 21 | 57 | 3 | 29 | 28 | 32 | 19 | 46 | 0 | 80 | 257 | 257 |
| C8629 | 62 | 98 | 46 | 41 | 11 | 67 | 0 | 32 | 36 | 32 | 10 | 36 | 0 | 94 | 273 | 273 |
| B8629 | 61 | 93 | 51 | 45 | 14 | 43 | 1 | 25 | 21 | 26 | 30 | 32 | 0 | 86 | 235 | 235 |
| N8629 | 61 | 84 | 60 | 54 | 2 | 41 | 0 | 21 | 19 | 21 | 41 | 23 | 0 | 82 | 206 | 206 |
| C16391 | 63 | 94 | 50 | 45 | 5 | 52 | 0 | 28 | 26 | 28 | 24 | 31 | 0 | 91 | 250 | 250 |
| B16391 | 63 | 121 | 23 | 20 | 37 | 65 | 0 | 34 | 17 | 34 | 6 | 58 | 0 | 97 | 310 | 310 |
| N16391 | 62 | 93 | 51 | 47 | 5 | 49 | 0 | 28 | 23 | 28 | 28 | 31 | 0 | 90 | 237 | 237 |

## Final movement by matched pass

The comparison below is from traversal five to six under characters. New means exact for the first time at the sixth measured endpoint, including the e8 baseline among prior observations. Gains and losses are paired by ID.

| Arm | E+ | E- | E new | C+ | C- | C new | Rank+ | Rank- | Rank new | Verified 5/6 | Support lost 5/6 | Delivered 5/6 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C8629 | 5 | 2 | 3 | 7 | 2 | 3 | 5 | 7 | 2 | 14/19 | 9/7 | 383/424 |
| B8629 | 3 | 2 | 2 | 4 | 4 | 0 | 5 | 4 | 4 | 15/23 | 13/9 | 377/362 |
| N8629 | 1 | 0 | 0 | 0 | 3 | 0 | 6 | 5 | 2 | 10/2 | 19/16 | 324/296 |
| C16391 | 6 | 4 | 3 | 2 | 7 | 1 | 5 | 1 | 1 | 25/6 | 7/8 | 425/367 |
| B16391 | 8 | 2 | 6 | 32 | 1 | 2 | 13 | 2 | 5 | 22/66 | 11/5 | 432/520 |
| N16391 | 2 | 3 | 1 | 4 | 3 | 1 | 4 | 8 | 3 | 7/6 | 12/10 | 339/346 |

## Measured objective allocation

Coverage, typing and sufficient status are different partitions. Covered means every candidate has an explicit decision or occurs in a recorded option. Typed requires a real requirement. The self-contained cases have an empty assignment. The base column includes all ordinary terms. Penalty includes the half weight. Pair includes its actual coefficient, attributed to the row carrying the pair log. Both endpoints always share the same partition. Sums are before batch division, clipping and Adam. Every batch has equal size. Loss share is not gradient share. Totals reconstructed from saved floats can differ at the last digits from the tensor sum.

| Arm | Group | Views | Base | Penalty | Pair | % of objective |
| --- | --- | --- | --- | --- | --- | --- |
| C8629 | all | 864 | 591.64 | 230.09 | 35.74 | 100.0 |
| C8629 | covered | 240 | 105.29 | 58.81 | 0.0 | 19.14 |
| C8629 | incomplete | 624 | 486.36 | 171.28 | 35.74 | 80.86 |
| C8629 | typed | 84 | 84.32 | 19.3 | 0.0 | 12.08 |
| C8629 | empty assignment | 48 | 23.39 | 21.06 | 0.0 | 5.18 |
| C8629 | untyped | 732 | 483.94 | 189.73 | 35.74 | 82.73 |
| C8629 | sufficient | 762 | 545.32 | 204.95 | 35.74 | 91.67 |
| C8629 | non-sufficient | 102 | 46.32 | 25.14 | 0.0 | 8.33 |
| B8629 | all | 864 | 574.66 | 436.87 | 40.2 | 100.0 |
| B8629 | covered | 240 | 98.68 | 96.74 | 0.0 | 18.58 |
| B8629 | incomplete | 624 | 475.98 | 340.14 | 40.2 | 81.42 |
| B8629 | typed | 84 | 77.73 | 39.58 | 0.0 | 11.15 |
| B8629 | empty assignment | 48 | 24.22 | 22.78 | 0.0 | 4.47 |
| B8629 | untyped | 732 | 472.71 | 374.51 | 40.2 | 84.38 |
| B8629 | sufficient | 762 | 531.45 | 408.47 | 40.2 | 93.19 |
| B8629 | non-sufficient | 102 | 43.21 | 28.41 | 0.0 | 6.81 |
| N8629 | all | 864 | 608.66 | 242.89 | 0.0 | 100.0 |
| N8629 | covered | 240 | 104.51 | 64.31 | 0 | 19.83 |
| N8629 | incomplete | 624 | 504.15 | 178.58 | 0.0 | 80.17 |
| N8629 | typed | 84 | 94.45 | 18.11 | 0 | 13.22 |
| N8629 | empty assignment | 48 | 25.31 | 23.11 | 0 | 5.69 |
| N8629 | untyped | 732 | 488.9 | 201.67 | 0.0 | 81.1 |
| N8629 | sufficient | 762 | 561.54 | 215.03 | 0.0 | 91.2 |
| N8629 | non-sufficient | 102 | 47.12 | 27.86 | 0 | 8.8 |
| C16391 | all | 864 | 596.85 | 229.45 | 35.18 | 100.0 |
| C16391 | covered | 240 | 103.44 | 62.08 | 0.0 | 19.21 |
| C16391 | incomplete | 624 | 493.41 | 167.37 | 35.18 | 80.79 |
| C16391 | typed | 84 | 91.29 | 20.12 | 0.0 | 12.93 |
| C16391 | empty assignment | 48 | 22.67 | 25.36 | 0.0 | 5.58 |
| C16391 | untyped | 732 | 482.89 | 183.98 | 35.18 | 81.49 |
| C16391 | sufficient | 762 | 553.96 | 199.62 | 35.18 | 91.56 |
| C16391 | non-sufficient | 102 | 42.89 | 29.83 | 0.0 | 8.44 |
| B16391 | all | 864 | 585.4 | 438.44 | 41.55 | 100.0 |
| B16391 | covered | 240 | 99.22 | 92.1 | 0.0 | 17.96 |
| B16391 | incomplete | 624 | 486.18 | 346.33 | 41.55 | 82.04 |
| B16391 | typed | 84 | 85.2 | 44.82 | 0.0 | 12.2 |
| B16391 | empty assignment | 48 | 23.89 | 29.83 | 0.0 | 5.04 |
| B16391 | untyped | 732 | 476.31 | 363.79 | 41.55 | 82.75 |
| B16391 | sufficient | 762 | 541.9 | 403.67 | 41.55 | 92.65 |
| B16391 | non-sufficient | 102 | 43.5 | 34.77 | 0.0 | 7.35 |
| N16391 | all | 864 | 605.22 | 222.81 | 0.0 | 100.0 |
| N16391 | covered | 240 | 105.36 | 58.88 | 0 | 19.84 |
| N16391 | incomplete | 624 | 499.86 | 163.93 | 0.0 | 80.16 |
| N16391 | typed | 84 | 95.27 | 19.17 | 0 | 13.82 |
| N16391 | empty assignment | 48 | 22.92 | 24.05 | 0 | 5.67 |
| N16391 | untyped | 732 | 487.04 | 179.59 | 0.0 | 80.51 |
| N16391 | sufficient | 762 | 562.02 | 194.57 | 0.0 | 91.37 |
| N16391 | non-sufficient | 102 | 43.2 | 28.24 | 0 | 8.63 |

## Individual failures

### e8 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, verified, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | missing, core, unk, both |
| 063dd901692eddc6f02c1cfcf5accfc98347d45f2e3b332af1679c626ed6618c | empty | verified |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core |
| 0a4e67dd1990aa32b8a361c58b8baaa954a0686795be9efe434921da7bf1e8aa | implicit | missing, core |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | verified, unk |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | verified, unk |
| 24c17fb9b699d6462939ffc3d2071104d59d2d253006d9e3896b0362703e6a10 | multi | missing, core |
| 26ce1dbdce41b0b303a8fc8b38ddaa142efd3c9dcfc741a6a3d1bd05cb2abdd4 | empty | verified |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | verified, unk |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | missing, core, verified, unk, both |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | verified, unk |
| 31a9ecdf17f031aee66780c56b53c69859848d93abacb084a4eaa36ab09c0084 | explicit reply | verified |
| 33abb70c99fe42081e55922bdf13617aa5d93b875cb861bc0373f2258bbfe8c3 | implicit | missing, core |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 34fa28010ca9cdf9c669b633b1300393ee92dfcd29d319586ce4b864a42c8e95 | explicit reply | missing, core, verified, both |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | verified, unk |
| 3893072226480fca91d7b0cbb268b4f4c5c111c45af04084d4ddb356e633397b | multi | missing, core |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | verified, unk |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | verified, unk |
| 446247deee7b25aac59e1b12c4065a05bd4fa6aacace279029ab44ce3bbb21c4 | implicit | missing, core |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | verified, unk |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, verified, both |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | verified, unk |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | verified |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 500710972a94846c684e0e1a1961bb6ea1bb9b389ca959e6930aa2ce532ff137 | empty | verified |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | verified, unk |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | verified, unk |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 6494ad47e5fd32f10a60a3cafb385c8f82060d7ee3438d12ae79b17504769a27 | same window | verified, unk |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, verified, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | verified, unk |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | verified, unk |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core, verified, unk, both |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | verified |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, verified, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | verified, unk |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | missing, core, verified, both |
| 9bc022d06aeade3c4dfda2c325b1796fb54b864e28fb2611641e3996b5d8b8f9 | empty | verified |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | missing, core |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | verified, unk |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | verified, unk |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | verified, unk |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | missing, core, unk, both |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | verified, unk |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, other, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | verified, unk |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core, unk, both |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | verified, unk |
| d0324d5d0e593a71beb2c7f64d0218e8bffd2c14af2a5fd794fbaf0fe85bf556 | explicit reply | missing, core, verified, both |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | verified, unk |
| d628401c8ebf7ca02fb09c374e21a186e5fa7daf9970c07ee88d9beda9ba2389 | changing evidence | missing, core |
| dc2f46ff68f60c6a0e1a533f17e5d41932d1fc13c867c1ddb30dc6643db572c6 | empty | verified |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | missing, core |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | verified, unk |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, unk, both |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core, verified, unk, both |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | verified, unk |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | unk, onlyU, checked |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | verified, unk |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | verified, unk |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core |
| f944e785e8c6efae731d674dbc468ed0b72113d7f76e8a863ba1166a08b62432 | multi | missing, core |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, core, refused |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | verified |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | verified, unk |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### f1 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | unk, onlyU, checked |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | missing, core, unk, both |
| 063dd901692eddc6f02c1cfcf5accfc98347d45f2e3b332af1679c626ed6618c | empty | verified |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core, unk, both |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 24c17fb9b699d6462939ffc3d2071104d59d2d253006d9e3896b0362703e6a10 | multi | missing, core |
| 26ce1dbdce41b0b303a8fc8b38ddaa142efd3c9dcfc741a6a3d1bd05cb2abdd4 | empty | verified |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | unk, onlyU, checked |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 34fa28010ca9cdf9c669b633b1300393ee92dfcd29d319586ce4b864a42c8e95 | explicit reply | verified |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3893072226480fca91d7b0cbb268b4f4c5c111c45af04084d4ddb356e633397b | multi | missing, core |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core, unk, both |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | missing, core, unk, both |
| 446247deee7b25aac59e1b12c4065a05bd4fa6aacace279029ab44ce3bbb21c4 | implicit | missing, core |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, unk, both |
| 4bc0e1ff0238a7ba1b0d31e7f55fe3ef141a1079167e3c5a4059d68e8df20d0e | single | verified |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core, unk, both |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core, verified, both |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 500710972a94846c684e0e1a1961bb6ea1bb9b389ca959e6930aa2ce532ff137 | empty | verified |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core, unk, both |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 6f9c6ea48f2c5eae3bd4379f47cddf0da71dd2a86d8458522c3a2c33b6ae0578 | changing evidence | verified |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, unk, both |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core, verified, both |
| 7c222702a2825b4c5909befdba624548b6ab61b60f5c8916d22a8d68d8c34d82 | alternatives | other, checked |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core, verified, unk, both |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, verified, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core, unk, both |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | unk, onlyU, checked |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | verified, unk |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9bc022d06aeade3c4dfda2c325b1796fb54b864e28fb2611641e3996b5d8b8f9 | empty | verified |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | verified |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, verified, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | unk, onlyU, checked |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | unk, onlyU, checked |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | missing, core, unk, both |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core, unk, both |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, other, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | unk, onlyU, checked |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core, unk, both |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | unk, onlyU, checked |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | unk, onlyU, checked |
| d628401c8ebf7ca02fb09c374e21a186e5fa7daf9970c07ee88d9beda9ba2389 | changing evidence | missing, core |
| dc2f46ff68f60c6a0e1a533f17e5d41932d1fc13c867c1ddb30dc6643db572c6 | empty | verified |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | missing, core |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | unk, onlyU, checked |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | missing, core, unk, both |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core, unk, both |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | verified, unk |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | verified |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, other, checked |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | missing, core |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### C8629 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | unk, onlyU, checked |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core, verified, unk, both |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core, unk, both |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core, verified, unk, both |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core, unk, both |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core, verified, unk, both |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | unk, onlyU, checked |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core, unk, both |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core, unk, both |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, verified, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core, unk, both |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core, unk, both |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core, unk, both |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | verified, unk |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | unk, onlyU, checked |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | unk, onlyU, checked |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, onlyU, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | unk, onlyU, checked |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, unk, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core, unk, both |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core, unk, both |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | verified, unk |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core, unk, both |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### B8629 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | unk, onlyU, checked |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core, verified, both |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | missing, core, unk, both |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 34fa28010ca9cdf9c669b633b1300393ee92dfcd29d319586ce4b864a42c8e95 | explicit reply | verified |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | missing, core, unk, both |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | verified, unk |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | verified, unk |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core, verified, both |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 500710972a94846c684e0e1a1961bb6ea1bb9b389ca959e6930aa2ce532ff137 | empty | verified |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6d5c7390d0623265f314991e4bcf5bb9579a7a8369af59a43d0572c6b32ad247 | same topic scope | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 7c222702a2825b4c5909befdba624548b6ab61b60f5c8916d22a8d68d8c34d82 | alternatives | other, checked |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, verified, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, verified, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core, unk, both |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, verified, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core, verified, unk, both |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | missing, core |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | verified |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### N8629 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core, unk, both |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | missing, core, unk, both |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | missing, core, unk, both |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, unk, both |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | verified, unk |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | missing, core |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing, unk, both |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core, unk, both |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | missing, core |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | missing, core |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### C16391 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, verified, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core, unk, both |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core, verified, both |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core, unk, both |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core, unk, both |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, unk, both |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core, unk, both |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6d5c7390d0623265f314991e4bcf5bb9579a7a8369af59a43d0572c6b32ad247 | same topic scope | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | verified |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core, unk, both |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core, unk, both |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing, unk, both |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, unk, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | unk, onlyU, checked |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | verified |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core, unk, both |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |

### B16391 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, verified, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | verified, unk |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | verified |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core, unk, both |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, verified, unk, both |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | verified, unk |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | unk, onlyU, checked |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, verified, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | verified |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | verified, unk |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | verified, unk |
| 31a9ecdf17f031aee66780c56b53c69859848d93abacb084a4eaa36ab09c0084 | explicit reply | missing, core |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | verified, unk |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, verified, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | unk, onlyU, checked |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | verified, unk |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | verified, unk |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core, verified, both |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core, unk, both |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | verified, unk |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | verified, unk |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6d5c7390d0623265f314991e4bcf5bb9579a7a8369af59a43d0572c6b32ad247 | same topic scope | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, verified, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | verified, unk |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | verified |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core, verified, unk, both |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, verified, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core, verified, unk, both |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | verified, unk |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | verified, unk |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | verified, unk |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | verified, unk |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | verified, unk |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | unk, onlyU, checked |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, onlyU, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | unk, onlyU, checked |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | verified, unk |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, verified, unk, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core, verified, both |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | unk, onlyU, checked |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | verified, unk |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | verified, unk |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | verified |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, onlyU, checked |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | unk, onlyU, checked |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |

### N16391 characters

| Case | Category | Failure flags |
| --- | --- | --- |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | unk, onlyU, checked |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core, unk, both |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9bc022d06aeade3c4dfda2c325b1796fb54b864e28fb2611641e3996b5d8b8f9 | empty | verified |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing, unk, both |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, unk, both |
| dc2f46ff68f60c6a0e1a533f17e5d41932d1fc13c867c1ddb30dc6643db572c6 | empty | verified |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, refused |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | unk, onlyU, checked |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core, unk, both |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | missing, core, unk, both |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, onlyU, checked |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | missing, core |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core, unk, both |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | missing, core, refused |

### e8 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, verified, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | missing, core, unk, both |
| 063dd901692eddc6f02c1cfcf5accfc98347d45f2e3b332af1679c626ed6618c | empty | verified |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core |
| 0a4e67dd1990aa32b8a361c58b8baaa954a0686795be9efe434921da7bf1e8aa | implicit | missing, core |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | verified, unk |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | verified, unk |
| 24c17fb9b699d6462939ffc3d2071104d59d2d253006d9e3896b0362703e6a10 | multi | missing, core |
| 26ce1dbdce41b0b303a8fc8b38ddaa142efd3c9dcfc741a6a3d1bd05cb2abdd4 | empty | verified |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | verified, unk |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | missing, core, verified, unk, both |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | verified, unk |
| 31a9ecdf17f031aee66780c56b53c69859848d93abacb084a4eaa36ab09c0084 | explicit reply | verified |
| 33abb70c99fe42081e55922bdf13617aa5d93b875cb861bc0373f2258bbfe8c3 | implicit | missing, core |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 34fa28010ca9cdf9c669b633b1300393ee92dfcd29d319586ce4b864a42c8e95 | explicit reply | missing, core, verified, both |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | verified, unk |
| 3893072226480fca91d7b0cbb268b4f4c5c111c45af04084d4ddb356e633397b | multi | missing, core |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | verified, unk |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | verified, unk |
| 446247deee7b25aac59e1b12c4065a05bd4fa6aacace279029ab44ce3bbb21c4 | implicit | missing, core |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | verified, unk |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, verified, both |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | verified, unk |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | verified |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 500710972a94846c684e0e1a1961bb6ea1bb9b389ca959e6930aa2ce532ff137 | empty | verified |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | verified, unk |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | verified, unk |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 6494ad47e5fd32f10a60a3cafb385c8f82060d7ee3438d12ae79b17504769a27 | same window | verified, unk |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, verified, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | verified, unk |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | verified, unk |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core, verified, unk, both |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | verified |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, verified, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | verified, unk |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | missing, core, verified, both |
| 9bc022d06aeade3c4dfda2c325b1796fb54b864e28fb2611641e3996b5d8b8f9 | empty | verified |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | missing, core |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | verified, unk |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | verified, unk |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | verified, unk |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | missing, core, unk, both |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | verified, unk |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, other, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | verified, unk |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core, unk, both |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | verified, unk |
| d0324d5d0e593a71beb2c7f64d0218e8bffd2c14af2a5fd794fbaf0fe85bf556 | explicit reply | missing, core, verified, both |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | verified, unk |
| d628401c8ebf7ca02fb09c374e21a186e5fa7daf9970c07ee88d9beda9ba2389 | changing evidence | missing, core |
| dc2f46ff68f60c6a0e1a533f17e5d41932d1fc13c867c1ddb30dc6643db572c6 | empty | verified |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | missing, core |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | verified, unk |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, unk, both |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core, verified, unk, both |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | verified, unk |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | unk, onlyU, checked |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | verified, unk |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | verified, unk |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core |
| f944e785e8c6efae731d674dbc468ed0b72113d7f76e8a863ba1166a08b62432 | multi | missing, core |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, other, checked |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | verified |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | verified, unk |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### f1 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | unk, onlyU, checked |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | missing, core, unk, both |
| 063dd901692eddc6f02c1cfcf5accfc98347d45f2e3b332af1679c626ed6618c | empty | verified |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core, unk, both |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 24c17fb9b699d6462939ffc3d2071104d59d2d253006d9e3896b0362703e6a10 | multi | missing, core |
| 26ce1dbdce41b0b303a8fc8b38ddaa142efd3c9dcfc741a6a3d1bd05cb2abdd4 | empty | verified |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | unk, onlyU, checked |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 34fa28010ca9cdf9c669b633b1300393ee92dfcd29d319586ce4b864a42c8e95 | explicit reply | verified |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3893072226480fca91d7b0cbb268b4f4c5c111c45af04084d4ddb356e633397b | multi | missing, core |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core, unk, both |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | missing, core, unk, both |
| 446247deee7b25aac59e1b12c4065a05bd4fa6aacace279029ab44ce3bbb21c4 | implicit | missing, core |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, unk, both |
| 4bc0e1ff0238a7ba1b0d31e7f55fe3ef141a1079167e3c5a4059d68e8df20d0e | single | verified |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core, unk, both |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core, verified, both |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 500710972a94846c684e0e1a1961bb6ea1bb9b389ca959e6930aa2ce532ff137 | empty | verified |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core, unk, both |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 6f9c6ea48f2c5eae3bd4379f47cddf0da71dd2a86d8458522c3a2c33b6ae0578 | changing evidence | verified |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, unk, both |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core, verified, both |
| 7c222702a2825b4c5909befdba624548b6ab61b60f5c8916d22a8d68d8c34d82 | alternatives | other, checked |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core, verified, unk, both |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, verified, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core, unk, both |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | unk, onlyU, checked |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | verified, unk |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9bc022d06aeade3c4dfda2c325b1796fb54b864e28fb2611641e3996b5d8b8f9 | empty | verified |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | verified |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, verified, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | unk, onlyU, checked |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | unk, onlyU, checked |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | missing, core, unk, both |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core, unk, both |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, other, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | unk, onlyU, checked |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core, unk, both |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | unk, onlyU, checked |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | unk, onlyU, checked |
| d628401c8ebf7ca02fb09c374e21a186e5fa7daf9970c07ee88d9beda9ba2389 | changing evidence | missing, core |
| dc2f46ff68f60c6a0e1a533f17e5d41932d1fc13c867c1ddb30dc6643db572c6 | empty | verified |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | missing, core |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | unk, onlyU, checked |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | missing, core, unk, both |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | missing, core, unk, both |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core, unk, both |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | verified, unk |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | verified |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, other, checked |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | missing, core |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### C8629 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | unk, onlyU, checked |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core, verified, unk, both |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core, unk, both |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core, verified, unk, both |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core, unk, both |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core, verified, unk, both |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | unk, onlyU, checked |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core, unk, both |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core, unk, both |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, verified, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core, unk, both |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core, unk, both |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core, unk, both |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | verified, unk |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | unk, onlyU, checked |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | unk, onlyU, checked |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, onlyU, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | unk, onlyU, checked |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, unk, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core, unk, both |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | unk, onlyU, checked |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core, unk, both |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | verified, unk |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core, unk, both |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### B8629 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | unk, onlyU, checked |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core, verified, both |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | missing, core, unk, both |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 34fa28010ca9cdf9c669b633b1300393ee92dfcd29d319586ce4b864a42c8e95 | explicit reply | verified |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | missing, core, unk, both |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | verified, unk |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | verified, unk |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core, verified, both |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 500710972a94846c684e0e1a1961bb6ea1bb9b389ca959e6930aa2ce532ff137 | empty | verified |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6d5c7390d0623265f314991e4bcf5bb9579a7a8369af59a43d0572c6b32ad247 | same topic scope | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 7c222702a2825b4c5909befdba624548b6ab61b60f5c8916d22a8d68d8c34d82 | alternatives | other, checked |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, verified, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, verified, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core, unk, both |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, verified, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | unk, onlyU, checked |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core, verified, unk, both |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | missing, core |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | verified |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### N8629 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core, unk, both |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | missing, core, unk, both |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core, unk, both |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | missing, core, unk, both |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, unk, both |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | verified, unk |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | missing, core |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing, unk, both |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | unk, onlyU, checked |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core, unk, both |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | missing, core |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | missing, core |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |
| ff956b7199b482d8fb67586f85790d6af625286c2d03c69db20ca34786a65939 | alternatives | missing |

### C16391 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 0111b297e100d4f312311f8c2c7264fbbca1d7a9db9c8900641ed84b001d6aa4 | cross window | missing, core |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, verified, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | missing, core, unk, both |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core, verified, both |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core, unk, both |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core, unk, both |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core, unk, both |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core, unk, both |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6d5c7390d0623265f314991e4bcf5bb9579a7a8369af59a43d0572c6b32ad247 | same topic scope | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9cf2fa0a7a875764dae636b7fa0cb430e7fa054c6cb23aebc61ae7170451acd9 | support | verified |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core, unk, both |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core, unk, both |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing, unk, both |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, unk, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | unk, onlyU, checked |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | missing, core |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | unk, onlyU, checked |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core, unk, both |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | verified |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | missing, unk, both |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core, unk, both |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |

### B16391 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, verified, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | verified, unk |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | verified |
| 0d773132baa651c8365da9c87a3cda748132b0fb6aecc677625f3935c9e08569 | cross window | missing, core, unk, both |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, verified, unk, both |
| 11532d7cc3a73572136ab1a5d97a9c0ff59ec0fb1f38e14f6e637f569989adfb | support | verified |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | verified, unk |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | unk, onlyU, checked |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, verified, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | verified |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | verified, unk |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | verified, unk |
| 31a9ecdf17f031aee66780c56b53c69859848d93abacb084a4eaa36ab09c0084 | explicit reply | missing, core |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | verified, unk |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core, verified, unk, both |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | unk, onlyU, checked |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | verified, unk |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | verified, unk |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core, verified, both |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core, unk, both |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | verified, unk |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | verified, unk |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6d5c7390d0623265f314991e4bcf5bb9579a7a8369af59a43d0572c6b32ad247 | same topic scope | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, verified, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | verified, unk |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | verified |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core, verified, unk, both |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, verified, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core, verified, unk, both |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | verified, unk |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | verified, unk |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 95ea07908e6f16dd3329e518bdb8bf7a2b5898d418cf4baeba84575297d5eb14 | same window | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | verified, unk |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | verified, unk |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | verified, unk |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core, verified, both |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | unk, onlyU, checked |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | unk, onlyU, checked |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | unk, onlyU, checked |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | verified, unk |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, verified, unk, both |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | unk, onlyU, checked |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core, verified, both |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | unk, onlyU, checked |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | verified, unk |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | verified, unk |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | verified |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | unk, onlyU, checked |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, onlyU, checked |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | unk, onlyU, checked |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |

### N16391 matched-tokens

| Case | Category | Failure flags |
| --- | --- | --- |
| 01577e7a5e06c85de83bf6b7101199c85482fad10c93809d18f253b095f3d257 | same window | missing, core, unk, both |
| 040b6abdaca89c5af1ace96f0292cb4ac38157a215ea7a924181ea8b875029d7 | same window | unk, onlyU, checked |
| 0412b113f4ab5e4da9a95974f8d07445062ff3cc347000b20f4efaa1dc937ad2 | joint chats | unk, onlyU, checked |
| 08d21224a3760c55761647b9c6c2e8a8229a921e25c754db2b840decd5dc5e85 | same window | missing, core, unk, both |
| 102286fc9b69177c75f69de8ce853797240c53d9bc8397459614ce82086e61fc | cross window | missing, core, unk, both |
| 1304a9ac53cd79482fbc65a436ffef14e432b5293316669f58ce403f81dc0a76 | cross window | missing, core |
| 1874a693ca5122cc51745fcc78a96dea06cb9a5c425b843c5787d3385db0bec8 | cross window | missing, core, unk, both |
| 1bd965574eb592c9d3533b1b1f0cd8bcb5311da6abf27b9a1f292bb81ec5a7b9 | cross window | missing, core, unk, both |
| 2adeb31a500f6eb800ff1f75db82f7ca29719977d345b5f2b84801186f913719 | cross window | missing, core |
| 2c608df8f5f563343691fe3097ee55c87e9d93f41b926552580f2e6c587887f0 | earlier implicit | unk, onlyU, checked |
| 2e62858e9c438b6e4ff2571f1f36308791d36cc51927c7cb76d37fc7c717fafc | same window | unk, onlyU, checked |
| 30861c4d80b1ade62c88121690fed3fbe0750ec76ea71abecbce6d8064877e3c | same window | missing, core, unk, both |
| 341aa13e82b3b2bb3170102aea5948e77130189b1476920bcf783cd505ef7743 | alternatives | missing |
| 34baaade737b12bd0158c9b6dfdb9f9568403e4ae3166d1998cd49b6189941c0 | cross window | missing, core |
| 3887cea55b6c8f8cf411ff2509e3680da6a86cc303fb6afb82b5d790b51aaff6 | same topic scope | unk, onlyU, checked |
| 3c2ba5a5ff7e8fe72f136f1de719cc6be934994b543a4f3a0d274ed5f45bac7f | cross window | missing, core |
| 3f7fd46b423ad3baac26066477285ef09e0a6fb63b68829a2bce7eb10f67867c | earlier implicit | unk, onlyU, checked |
| 41d098b630b4e34ce2b32679b6bbec51190be2305177e2c0e9375ec80dcf66f9 | same window | missing, core |
| 41df5a0aa183776b725e32ebbff739c5d405da6c5dd51687ae600bc6818ec4ab | cross window | unk, onlyU, checked |
| 475105f5117a8d0ae9b2a47dfed45ef672b8603c91b06e82cd32199ab1e0e694 | same window | missing, core, unk, both |
| 48476036f54172a3f5d1918190bbc4dc4de545a89c2037ae6edd672265b32a3f | cross window | missing, core |
| 4d2cb68aec27a68528f25e27c3f381282066d0279c4b03e40b3b80580ddb2476 | cross window | missing, core |
| 4ea3ace140024ec46b900ff0579e471281cce3f53a293487d10de415acf13cc8 | support | missing, core |
| 4f67028a52303c5030344e31a29405626b59ced1e27d346a81a77d41c9810448 | alternatives | missing |
| 5789895798f34223650223d3077381fff0e0587441c56b493b3e4b8e71dce5e3 | same topic scope | unk, onlyU, checked |
| 5793354de8b584ac435d9fdd92181cd850033fdc26ede2bf9df072a48efc5be3 | cross window | missing, core |
| 5ddbb08d25e1c18bc08eeb389ee6ebfd117915a5dd39b918cfce103a46c23667 | earlier implicit | unk, onlyU, checked |
| 612c1e545785bdc730fa64ba891b28052a46afd658cc8b9bec50e1055f2c974c | joint chats | unk, onlyU, checked |
| 629e2ce62009a6d407a467b10e695b3d091cd041f42b341d168bb296bea83970 | same topic scope | unk, onlyU, checked |
| 6399ed44758eda2bf201b5514b0face17ed2b2a6cb62d8bbd637bc9e8909fd2b | cross window | missing, core, unk, both |
| 642e8a2878541e9ae5d562e2a439fc0784f37989c644040bafe62eb945301c2f | joint chats | unk, onlyU, checked |
| 66940c1a9b781b2994212701a5fef94e79b318039b26d15f839c59ebbc61d94d | same window | missing, core |
| 6973d65088143f08cf712abe836fb83c2ebe3bd9b201d99cb6d13470766d9faa | joint chats | unk, onlyU, checked |
| 6dcbb1017cc3b7f6e349f0ee736244f463eed5fafeb40ce1bd19885b0646641d | earlier implicit | unk, onlyU, checked |
| 6e09b7f8dff247bc3e1254a8aa1effed58b88003a6d8af92042b2bb6df09605b | same topic scope | unk, onlyU, checked |
| 70491db67bb80905996eb076d332d4e41e0847d7971cfe0c4532809f4df98a37 | cross window | missing, core, unk, both |
| 77a2b759d5cd61e2b21e81ccc60c5e692ceb468a3fd52cc639fbfd6028e42244 | cross window | missing, core |
| 79c77a3b5e00821cca6158feaa3d4d316b9ccb47f8c2c9e9969d1544f510f27d | cross window | missing, core |
| 7eb58a6e62f0e1f1a19751191af924ca0bb657e9cce93876a2ec7cbccb00641d | same window | missing, core |
| 7efeaea64ed5f4fb8d7b292cb2e17b4d3f599beb805e89059c355b67b45934ff | cross window | missing, core, unk, both |
| 8598cb701e8b1c2c487937257447dd1c409b6fcab2dce8d281f6863b7f6aa250 | earlier implicit | unk, onlyU, checked |
| 866f6aabe1a0969fa0a644a06bd0bad982c88084f5a609066176280db285df0d | same window | missing, core |
| 8917d1e4fe4ea55643bcc260a3a9b444b48c46dbe202c423208c008365cda8c6 | support | missing, core |
| 8c4f855ca0aafb9d5e8bb3080de4a858c1509a96c38f0f5c7136dc4e606261c0 | cross window | missing, core, unk, both |
| 8d8121ce49d275ea0a3018dc0661e5ab219d39000c7031f25becd157c165a80e | same topic scope | unk, onlyU, checked |
| 902b0c427a2d0cffe6f3115c584a9facfdd53062f5be039e148dc0fc6dacf04e | same window | missing, core, unk, both |
| 92d98bb5d2359cb35e8b16fe07c55f396d98703550a46bbfab975d4a3200f107 | same topic scope | unk, onlyU, checked |
| 955db5fa61977f48838d19457965a9b93a772b488d6f3887a39c7481d6dfd498 | single | unk, onlyU, checked |
| 9b6a04a414921b3a3352a762ac2d4b8a4b31f06be0747af9e9b74a6225b0dbce | same window | unk, onlyU, checked |
| 9bc022d06aeade3c4dfda2c325b1796fb54b864e28fb2611641e3996b5d8b8f9 | empty | verified |
| 9ec2db5e64cc4c970c811eb9902338a5f43e9c33255fa3045baaff0d71849f9e | same window | missing, core, unk, both |
| a566bb828481655fb209969909e40db54061431e43bdb5755416d389107ab9a2 | same window | missing, core, unk, both |
| a65ec20804107635ab6f35d9af9d5ff835077edafdb44608f42b5a2cc923a778 | same window | missing, core |
| a77e5797aa70252b5f61b510b5999f0c8e30208f8242832e58b800bf62784b67 | joint chats | unk, onlyU, checked |
| b6e05f429c910e1f7d097bf3eba99513ee7cd12c677ad9ffe3c066cd0aa4d713 | support | missing, core |
| b730fa234725283ff0ffcdb33168bb0c4a082cece446f1c183e20baf8c7506b2 | same window | missing, core |
| ba922cdea24badcea10a3a2f180cff0d | alternatives | missing, unk, both |
| bfdddf5b861a1db63516dce86223b6546ba2937687e1d8a62560f58ff77bbd04 | cross window | missing, core, unk, both |
| ca03057456bf03dba815c22a64e962c503dc69dc90010e3f77bd76c9d078f8cb | alternatives | missing |
| cb16efe57a167e2a036bdb7aaf91b13fb20548e6d975bae3392c963bbefb970e | alternatives | missing, core |
| ccf753c327b3faa655509e7109128bed57f222c1d9b938ffcc6c29eb04c0c205 | cross window | missing, core |
| d2dfbd6f6c7f8aeeabdf89a6b7c39d7bc70eb87035231b5720256de1b78d4c4e | same window | missing, core, unk, both |
| dc2f46ff68f60c6a0e1a533f17e5d41932d1fc13c867c1ddb30dc6643db572c6 | empty | verified |
| dd2beb017288202f958e6b11ba01da29ecddc52d1bddd331faffd2c99eaac50b | implicit | unk, onlyU, checked |
| e036f5e6b0a430099bac5827de9241883149a196d72d8ae537864e6a95829a99 | same window | missing, core |
| e0def3d9b6389cda53344e89da29003f1b2d7a52430a84402e3ec2d33e8e466d | joint chats | unk, onlyU, checked |
| e3935fbcf6a72acf3b584bd5e8e105195438a37b242ef54641f7c2c4487352b4 | earlier implicit | unk, onlyU, checked |
| e4ef186a905a97b64bc6c8d548dc77d87996936e6dac9eeca8cf01c2048af8fb | single | verified |
| eb840db919fefef393bc65c21b5cf75c9b327996e4925984e63caae37f993731 | joint chats | unk, onlyU, checked |
| ebc2292edab696abf39e8550b51be26c1c3063fa31c66f5cdc1db21023ba6c67 | same window | missing, core |
| ec5aa3386e9a7f7830999991beb8ed5eb86c59b2643a694535dd70a64547eef4 | same window | missing, core |
| ee4ea68ad4db0092383f42ec8f97763d2e9b4037bac62f77189b9cea89cc8d81 | same window | unk, onlyU, checked |
| eec2e17f134a338a987d29d911b20188e49b199160e4028c5d55557572c03b40 | same window | missing, core, unk, both |
| ef19c61d53e8c872a00245aa0c8616b2f6f0e219cfabec15f8bee9746565fe57 | cross window | missing, core |
| f01865fbc119037056f4f3da061e9f02f99924a515058b7d01fec5a947beb2f6 | support | missing, core, verified, both |
| f298a71c2e4f96f5f48beea1a00515eec16f7e474fe2fb9e1db3acd940cc1b1c | support | missing, core, verified, both |
| f2fe1eac453db8e2a10e5db46aa78f91466855421e5a2eb79be9b57922f6e804 | cross window | missing, core, unk, both |
| f3ebfc9cc5b92a7cc0f7d511f5585e064519d96f5a1deb2570a9e323beb25f58 | joint chats | missing, core, unk, both |
| f956d25a9267482d783ff07952942b52 | alternatives | unk, onlyU, checked |
| fac901fa4a64eecaaa235eec1e6eaa243c9b47ffcde9bbd47fa33f76641b58d1 | support | missing, core |
| fafa307cfbfe73577537e631d5e4ee1910a3615e5e27bb3d2588913356cced4f | cross window | missing, core, unk, both |
| fcb1ff0731d2f27ba78a3a4490c75377ef623383e3127d198cc97f1a64cea963 | earlier implicit | unk, onlyU, checked |
