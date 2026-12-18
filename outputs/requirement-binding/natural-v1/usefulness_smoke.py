"""Small evaluator checks using constructed deliveries over one open natural example."""
from usefulness_live import board_cases, configuration, evaluate
cap = configuration('matched-tokens')
assert cap.limit == 8064
b, c = board_cases(["natural"])[0]
hist = c["history"]

msgs = {m["id"]:m for m in hist}
a,b1,d=list(msgs)[:3]
case=dict(c, accepted_selections=[[a],[b1]], verified_distractors=[d], supporting_originals=[a])
r=dict(board=b,raw=[a],routed=[a,b1,d],delivered=[b1,d],compression=[a,b1],capacity_failure=False,case_id=case["case_id"],wall_ms=30,compression_ms=2,arm="characters")
def ev(system="binder"):
    return evaluate(r,case,msgs,cap,system)
v=ev()
assert v['complete'] and not v["exact"] and v['amounts']['verified_unnecessary'][0]==1
w=ev('Compression')
assert w['amounts']['unverified'][0]==1 and w['amounts']['verified_unnecessary'][0]==0
for row in [v,w]:
    amounts = row['amounts']
    assert all(amounts['delivered'][k] == sum(amounts[g][k] for g in ('necessary','verified_unnecessary','unverified')) for k in range(3))
r.update(delivered=[b1],arm="matched-tokens")
assert ev()['exact']
r.update(delivered=[],raw=[a])
assert ev()['packing']==1 and not ev()['complete']
r.update(capacity_failure=True)
assert ev()['packing']==0 and ev()['refusal_loss']==1
case.update(accepted_selections=[[b1]],supporting_originals=[a])
r.update(capacity_failure=False,delivered=[a])
assert ev()['amounts']['unverified'][0]==1
case.update(accepted_selections=[[]],status="no_history_needed")
r.update(capacity_failure=True,delivered=[])
v=ev()
assert v["sc"] and not v["correct_empty"] and not v["exact"] and not v["complete"]
r.update(capacity_failure=False)
v=ev()
assert v["correct_empty"] and v["exact"] and v["complete"] and v["amounts"]["delivered"]==(0,0,0)
print("PASS: alternatives, verified distractor, unknown surplus, refusal, empty, both arms")