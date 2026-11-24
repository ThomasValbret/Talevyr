from test_lot16_acceptance import inbox,world,env,process,receipt

def test_restored_branch_explains_why_without_disclosing_hidden_state(inbox):
 q=inbox
 assert q['submit']('branch-explained17').status_code==201
 with q['s'].db() as c:c.execute("UPDATE parties SET native='restored-hidden-branch17' WHERE id=?",(q['party'],))
 process(q)
 row=receipt(q,'branch-explained17').json()
 assert row['status']=='needs_confirmation' and row['canReformulate']
 assert 'reprise de sauvegarde' in row['reason']
 assert 'restored-hidden-branch17' not in row['reason']
 assert not q['actions'] and row['native']=='native-a'
