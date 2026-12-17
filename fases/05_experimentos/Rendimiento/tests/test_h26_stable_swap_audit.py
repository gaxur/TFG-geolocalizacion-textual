import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from importlib import import_module

audit = import_module("fases.05_experimentos.Rendimiento.scripts.audit_h26_stable_swap")
evaluate_extended_window = audit.evaluate_extended_window
observe_pipeline = audit.observe_pipeline
owned_cgroups = audit.owned_cgroups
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


class ScopedWindowTests(unittest.TestCase):
    def test_only_reads_cgroups_bound_to_named_local_execution_receipts(self):
        operation = "a" * 64
        operation_id = str(uuid4())
        lease_id = str(uuid4())
        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            lease = root / "lease"
            lease.mkdir(mode=0o700)
            (lease / "lease.lock").touch(mode=0o600)
            cgroups = root / "cgroups"
            group = f"/user.slice/user-{os.getuid()}.slice/atlas-dq56-{operation_id}.service"
            own = cgroups / group.lstrip("/")
            own.mkdir(parents=True)
            (own / "cgroup.events").write_text("populated 0\n")
            neighbor = own.with_name(f"atlas-dq56-{uuid4()}.service")
            neighbor.mkdir()
            (neighbor / "cgroup.events").write_text("populated 1\n")
            claim = {
                "contract_version": "atlas-dq-exclusive-stage-lease-v1",
                "operation_sha256": operation, "operation_id": operation_id, "lease_id": lease_id,
            }
            execution = {"execution_id": uuid4().hex, "lease_id": lease_id, "cgroup_path": group}
            (lease / f"{operation}.claim.json").write_text(json.dumps(claim))
            receipt = lease / f"{operation}.execution.json"
            receipt.write_text(json.dumps(execution))
            with patch.object(audit.DockerInventory, "pipeline_absent", return_value=True) as inventory:
                scope = owned_cgroups([operation], lease, cgroups)
                self.assertEqual(observe_pipeline(lease, scope), {
                    "lease_free": True, "registered_cgroups": {operation: False},
                    "atlas_unleased_containers_clear": True, "verified": True,
                })
                inventory.assert_called_once_with()
            receipt.write_text(json.dumps({**execution, "cgroup_path": f"{Path(group).parent}/{neighbor.name}"}))
            with self.assertRaisesRegex(ValueError, "operación propia"):
                owned_cgroups([operation], lease, cgroups)

    def test_scoped_counts_and_veto_do_not_claim_process_identity(self):
        pipeline = {"verified": True, "lease_free": True, "registered_cgroups": {},
                    "atlas_unleased_containers_clear": True}
        rows = [dict(row(index + 1), compute_context_count=0, pipeline=pipeline) for index in range(31)]
        for sample in rows:
            sample.pop("compute_processes")
            sample.pop("ollama_status")
        self.assertTrue(evaluate_extended_window(rows)["passed"])
        rows[10]["compute_context_count"] = 1
        rows[11]["pipeline"] = {**pipeline, "atlas_unleased_containers_clear": False}
        self.assertEqual(evaluate_extended_window(rows)["blocking_reasons"], [
            "compute_contexts_present_or_unverified", "atlas_container_veto_or_unverified",
        ])


if __name__=='__main__':unittest.main()
