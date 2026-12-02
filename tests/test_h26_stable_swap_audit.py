import unittest
from scripts.audit_h26_stable_swap import evaluate_extended_window
from scripts.run_dialogue_v3_visual_worker_smoke import MINIMUM_RAM_BYTES
def row(index=1):
 return {'index':index,'system':{'ram_available_bytes':MINIMUM_RAM_BYTES+2**30,'swap_total_bytes':100,'swap_free_bytes':0,'swap_used_bytes':100},'memory_pressure':{'status':'VERIFIED','some':{'avg10':0.0},'full':{'avg10':0.0}},'vmstat':{'pswpin':1,'pswpout':2,'pgmajfault':3,'pgscan_direct':4,'pgsteal_direct':5,'oom_kill':0},'extra_vmstat':{'pgscan_kswapd':6,'pgsteal_kswapd':7},'compute_processes':[],'ollama_status':'no_model_resident'}
class ExtendedWindowTests(unittest.TestCase):
 def test_accepts_exactly_quiet_31_samples(self):
  result=evaluate_extended_window([row(i+1) for i in range(31)]);self.assertTrue(result['passed']);self.assertEqual(result['status'],'MEMORY_WINDOW_STABLE');self.assertTrue(result['swap_occupancy_is_not_automatic_failure'])
 def test_major_faults_are_diagnostic_but_do_not_mask_swap_activity(self):
  rows=[row(i+1) for i in range(31)]
  rows[-1]['vmstat']['pgmajfault']+=193
  result=evaluate_extended_window(rows)
  self.assertTrue(result['passed'])
  self.assertEqual(result['diagnostic_major_fault_delta'],193)
  self.assertIn('pgmajfault',result['active_counters'])
  rows[-1]['vmstat']['pswpout']+=1
  self.assertIn('mandatory_counter_activity',evaluate_extended_window(rows)['blocking_reasons'])
 def test_rejects_each_required_dimension(self):
  mutations=('pswpin','pgscan_kswapd','psi','ram','gpu','ollama')
  for mutation in mutations:
   with self.subTest(mutation=mutation):
    rows=[row(i+1) for i in range(31)]
    if mutation=='pswpin':rows[-1]['vmstat']['pswpin']+=1
    elif mutation=='pgscan_kswapd':rows[-1]['extra_vmstat']['pgscan_kswapd']+=1
    elif mutation=='psi':rows[-1]['memory_pressure']['some']['avg10']=.1
    elif mutation=='ram':rows[-1]['system']['ram_available_bytes']=MINIMUM_RAM_BYTES-1
    elif mutation=='gpu':rows[15]['compute_processes']=[{'pid':1}]
    else:rows[10]['ollama_status']='model_resident_or_unverified'
    self.assertFalse(evaluate_extended_window(rows)['passed'])
 def test_rejects_transient_counter_even_if_final_would_hide_no_event(self):
  rows=[row(i+1) for i in range(31)];rows[10]['compute_processes']=[{'pid':2}];self.assertIn('foreign_compute_process_present',evaluate_extended_window(rows)['blocking_reasons'])
if __name__=='__main__':unittest.main()
