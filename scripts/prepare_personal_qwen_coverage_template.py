"""Sella los dos controladores personales con un perfil Qwen de avisos de cobertura."""
from pathlib import Path
import argparse
import os
import subprocess
from tempfile import TemporaryDirectory

if __name__ == "__main__" and not __package__:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.personal_8080_case import (
    CONTROLLERS, CONTINUITY_TEMPLATE, COVERAGE_TEMPLATE, EXTERIOR_REFINEMENT_MODULES, LITERAL_REFINEMENT_TEMPLATE,
    ROOT, VERSIONED_TEMPLATE, binding, read, seal, substitute_once,
)


def prepare(profile, destination=None, *, literal_refinement=False, exclusions=None, park_audit=None,
            visual_grounding=None, automatic_visual_grounding=False):
    profile = profile.resolve()
    os.umask(0o077)
    manifest = profile / "modulos.json"
    modules = read(manifest)
    if "src.tfg_phase0.qwen_coverage_policy" not in modules or any(binding(Path(r["path"])) != r for r in modules.values()):
        raise ValueError("El perfil de avisos no corresponde a las fuentes selladas")
    continuity = "src.tfg_phase0.qwen_retrieval_continuity" in modules
    if continuity:
        from src.tfg_phase0.qwen_retrieval_continuity import UNITS_VERSION
        expected = UNITS_VERSION
    else:
        expected = "dialogue-en-cartographic-observations-units-v10"
    if literal_refinement and not continuity:
        raise ValueError("El perfil literal requiere continuidad hacia CT2L")
    if visual_grounding is not None and (not literal_refinement or destination is None):
        raise ValueError("El cotejo independiente requiere un perfil explícito de desarrollo con evidencia literal")
    if automatic_visual_grounding and (not literal_refinement or destination is None or visual_grounding is not None):
        raise ValueError("El cotejo automático requiere un perfil propio con evidencia literal")
    park_exports = {}
    if park_audit is not None:
        if not literal_refinement or destination is None:
            raise ValueError("El suplemento de parques requiere un destino explícito de desarrollo con evidencia literal")
        audit = read(park_audit)
        if set(audit) != {"centro","retiro"}:
            raise ValueError("La exportación debe identificar las dos regiones del catálogo")
        for region, entry in sorted(audit.items()):
            item = binding((park_audit.parent / (region+".geojsonseq")).resolve(strict=True))
            if item["sha256"] != entry["sha256"]:
                raise ValueError("Ha cambiado la exportación auditada de parques")
            park_exports[region] = item
    default_destination = CONTINUITY_TEMPLATE if continuity else COVERAGE_TEMPLATE
    destination = (destination or (LITERAL_REFINEMENT_TEMPLATE if literal_refinement else default_destination)).resolve()
    view_module = "dialogue_continuity_view" if continuity else "dialogue_coverage_view"
    if literal_refinement:
        view_module = "dialogue_literal_refinement_view"
    for name in CONTROLLERS:
        parent, dest = VERSIONED_TEMPLATE / name, destination / name
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=parent, check=True)
        dest.mkdir(exist_ok=True, parents=True)
        (dest / "expanded").mkdir(exist_ok=True)
        files = [line.split("  ", 1)[1] for line in (parent / "SHA256SUMS").read_text().splitlines()]
        changed = {}
        def put(filename, value):
            changed[filename] = seal(dest / filename, value)
            return changed[filename]

        scope = read(parent / "scope.json")
        if exclusions is not None:
            from src.tfg_phase0.dialogue_text_blocks import digest
            from src.tfg_phase0.private_photo_exclusion import PhotoExclusion
            previous = scope["exclusion"]
            original = Path(previous["path"])
            if binding(original)["sha256"] != previous["sha256"]:
                raise ValueError("Ha cambiado la exclusión fotográfica del controlador anterior.")
            previous_data, extended = read(original), read(exclusions)
            PhotoExclusion.load(exclusions, digest(extended))
            if any(row not in extended[key] for key in previous_data if key != "contract" for row in previous_data[key]):
                raise ValueError("El perfil exterior debe conservar todas las exclusiones previas.")
            filename = "literal-photo-exclusion.json"
            files.append(filename)
            scope["exclusion"] = {**put(filename, exclusions.read_bytes()), "canonical_sha256": digest(extended)}
        protocol = read(parent / "protocol.json")
        text = (profile / "preparador-qwen.py").read_text()
        worker = put("pgx_native_qwen_candidato.py", (profile / "worker-qwen.py").read_bytes())
        preparer = put("qwen-preparador-candidato.py", substitute_once(text, str(profile/"worker-qwen.py"), worker["path"]).encode())
        scope["qwen_mlp_candidate"].update(candidate_preparer=preparer, candidate_worker=worker)
        scope["historical_sources"].update(modules)
        scope["historical_sources"]["backend.atlas_api.dialogue_coverage_view"] = binding(ROOT / "backend/atlas_api/dialogue_coverage_view.py")
        if continuity:
            scope["historical_sources"]["backend.atlas_api.dialogue_continuity_view"] = binding(ROOT / "backend/atlas_api/dialogue_continuity_view.py")
        if literal_refinement:
            optional = ("src.tfg_phase0.osm_park_areas",) if park_exports else ()
            for module in (*EXTERIOR_REFINEMENT_MODULES,*optional):
                filename = f"literal-{module.rsplit('.', 1)[1]}.py"
                files.append(filename)
                contents = ROOT.joinpath(*module.split(".")).with_suffix(".py").read_bytes()
                scope["historical_sources"][module] = put(filename, contents)
            module = "backend.atlas_api.dialogue_refinement"
            original = Path(scope["historical_sources"][module]["path"])
            if binding(original) != scope["historical_sources"][module]:
                raise ValueError("El refinador base diverge del alcance sellado")
            files.append("literal-refinement.py")
            refinement_source = original.read_text()
            if visual_grounding is not None or automatic_visual_grounding:
                refinement_source = apply_visual_grounding(refinement_source, automatic=automatic_visual_grounding)
                review_module = ("src.tfg_phase0.visual_reranking" if automatic_visual_grounding
                                 else "src.tfg_phase0.visual_grounding_reference")
                for source_module in (review_module, "src.tfg_phase0.interactive_mapillary",
                                      "backend.atlas_api.dialogue_refinement_native"):
                    source = ROOT.joinpath(*source_module.split(".")).with_suffix(".py")
                    files.append(source.name)
                    data = source.read_bytes()
                    if automatic_visual_grounding and source_module == "src.tfg_phase0.interactive_mapillary":
                        from prepare_personal_dialogue_template import adapt_acquisition

                        data = adapt_acquisition(data.decode()).encode()
                    scope["historical_sources"][source_module] = put(source.name, data)
            if visual_grounding is not None:
                files.append("visual-grounding.json")
                scope["visual_grounding"] = put("visual-grounding.json", visual_grounding.read_bytes())
            if automatic_visual_grounding:
                scope["automatic_visual_grounding"] = True
            text = adapt_refiner(refinement_source)
            if park_exports:
                # El adaptador histórico recibe las exportaciones por identidad y comprueba los anillos en F2.
                assignment = f"self.park_exports = {{region:(Path(r['path']),r['sha256']) for region,r in {park_exports!r}.items()}}"
                text = substitute_once(text,"        self.profile = profile\n","        self.profile = profile\n        "+assignment+"\n")
                if 'parks = getattr(self, "park_exports", None)' not in text:
                    text = substitute_once(text,"OSMGeometryVerifier.from_f3_inputs(inputs)",
                                           "OSMGeometryVerifier.from_f3_inputs(inputs, park_export=self.park_exports[region])")
                    text = substitute_once(text,'geometry_policy="regional-f3-epsg25830")',
                                           'geometry_policy="regional-f3-epsg25830+complete-parks-"+digest({k:v[1] for k,v in self.park_exports.items()}))')
                scope["park_exports"] = park_exports
            scope["historical_sources"][module] = put("literal-refinement.py", text.encode())
        previous_modules = read(Path(scope["qwen_profile"]["sources"]["path"]))
        replacements = {old["path"]: modules[key] for key, old in previous_modules.items()}
        for refs in (scope["language_admission_sources"], scope["qwen_mlp_candidate"]["changed_sources"]):
            refs[:] = [replacements.get(r["path"], r) for r in refs]
        scope["language_admission_sources"].extend(modules[key] for key in sorted(modules.keys() - previous_modules.keys()))
        scope["qwen_profile"] = {"sources": binding(manifest), "parent": binding(parent / "scope.json")}
        protocol["qwen_profile"] = scope["qwen_profile"]
        protocol["expected_profile"]["qwen_units_prompt_version"] = expected
        if automatic_visual_grounding:
            protocol["expected_profile"]["vlm_max_views"] = 2
        scope["predeclared_protocol"] = put("protocol.json", protocol)
        if name == CONTROLLERS[1]:
            branch = read(parent / "permiso-rama.json")
            branch["parent"] = binding(destination / CONTROLLERS[0] / "scope.json")
            permission = put("permiso-rama.json", branch)
            scope.update(personal_review=permission, authority_source=permission)
        scope_ref = put("scope.json", scope)
        decoder = read(parent / "decoder-scope.json")
        decoder["parent"] = scope_ref
        decoder_ref = put("decoder-scope.json", decoder)
        for filename in files:
            if filename in changed:
                continue
            data = (parent / filename).read_bytes().replace(str(parent).encode(), str(dest).encode())
            if filename == "serve.py":
                data = substitute_once(data, b"dialogue-en-cartographic-observations-units-v7", expected.encode())
                data = substitute_once(data, b"from backend.atlas_api.dialogue_personal_view import personal_view",
                                       f"from backend.atlas_api.{view_module} import personal_view".encode())
                if literal_refinement:
                    data = substitute_once(data, b'        session["question_review_policy"] = QUESTION_REVIEW',
                                           b'        from src.tfg_phase0.literal_refinement_evidence import POLICY\n'
                                           b'        session["refinement_text_policy"] = POLICY\n'
                                           b'        session["question_review_policy"] = QUESTION_REVIEW')
                    if visual_grounding is not None:
                        store_name = b"ScopedStore" if name == CONTROLLERS[0] else b"ConfirmedStore"
                        call = b'app = create_app(poll_dialogue_approvals=True, expanded_store_factory=' + store_name
                        data = substitute_once(data, call + b')',
                            b'from src.tfg_phase0.visual_grounding_reference import load_visual_grounding_reference\n'
                            b'grounding = authorized["visual_grounding"]\n'
                            b'reference = load_visual_grounding_reference(bound(grounding), grounding["sha256"])\n'
                            b'os.environ["ATLAS_INTERACTIVE_VLM_MAX_VIEWS"] = "2"\n'
                            + call + b',\n'
                            b'                 visual_views_per_candidate=2, visual_grounding_reference=reference)')
                    if automatic_visual_grounding:
                        store_name = b"ScopedStore" if name == CONTROLLERS[0] else b"ConfirmedStore"
                        call = b'app = create_app(poll_dialogue_approvals=True, expanded_store_factory=' + store_name
                        data = substitute_once(data, call + b')', call + b', automatic_visual_grounding=True)')
                elif continuity:
                    definition = b"class ScopedStore(ExpansionSessions):\n"
                    data = substitute_once(data, definition, definition + b"""    def finish_ranking(self, session, event, code):
        from backend.atlas_api.dialogue_continuity_view import finish_with_text_guard
        if not finish_with_text_guard(self, session, event, code):
            super().finish_ranking(session, event, code)

""")
            if filename == "wire-questions.py":
                data = substitute_once(data, binding(parent / "decoder-scope.json")["sha256"].encode(), decoder_ref["sha256"].encode())
            put(filename, data)
        seal(dest / "SHA256SUMS", "".join(f"{changed[f]['sha256']}  {f}\n" for f in files).encode())
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=dest, check=True)


def apply_visual_grounding(source, *, automatic=False):
    patch = ROOT / "scripts/dialogue_personal_v04_grounding.patch"
    with TemporaryDirectory() as work:
        original = Path(work) / "refinement.py"
        candidate = Path(work) / "candidate.py"
        original.write_text(source)
        subprocess.run(["patch", "--silent", "--fuzz=0", "-o", str(candidate), str(original), str(patch)],
                       check=True)
        if automatic:
            automatic_patch = patch.with_name("dialogue_personal_v04_automatic.patch")
            subprocess.run(["patch", "--silent", "--fuzz=0", str(candidate), str(automatic_patch)], check=True)
        return candidate.read_text()


def adapt_refiner(text):
    """Conecta las dos ramas literales a los verificadores y al ranking ya sellados."""
    if '"physical_results": qualified_results,' in text:
        text = substitute_once(text, '''        qualified_results = {
            task["task_id"]: qualify_visual_verdict(task["claim"], results[task["task_id"]])
            for task in plan["physical"]["tasks"]
        }
        outcome = combine_visual_refinement(
            visual, plan, qualified_results,''', '''        outcome = combine_visual_refinement(
            visual, plan, results,''')
        text = substitute_once(text, '"physical_results": qualified_results,', '"physical_results": outcome["physical_results"],')
    text = substitute_once(text, '    def osm(self, operation, payload, directory, cancelled):\n',
                           '    def osm(self, operation, payload, directory, cancelled):\n'
                           '        from .dialogue_literal_refinement import POLICY, score_literal_osm\n'
                           '        handoff = payload["handoff"]\n'
                           '        if handoff["provenance"].get("refinement_text_policy") == POLICY:\n'
                           '            return score_literal_osm(self, refinement(handoff), operation, directory, cancelled)\n')
    text = substitute_once(text, '''        reviewed = visual_claims(source)
        details = grounded_visual_details(source, reviewed)''', '''        from .dialogue_literal_refinement import POLICY, literal_visual_extraction
        literal_audit = {}
        if handoff["provenance"].get("refinement_text_policy") == POLICY:
            reviewed, details, literal_audit = literal_visual_extraction(source)
        else:
            reviewed = visual_claims(source)
            details = grounded_visual_details(source, reviewed)''')
    return substitute_once(text, '            "grounded_text_details": details,',
                           '            "grounded_text_details": details, **literal_audit,')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--destino", type=Path)
    parser.add_argument("--cotejo-visual", type=Path, help="Dictamen independiente sellado con la entrada V04")
    parser.add_argument("--cotejo-automatico", action="store_true", help="Cotejo por vínculo y secuencia")
    parser.add_argument("--evidencia-literal", action="store_true")
    parser.add_argument("--exclusions", type=Path, help="Manifiesto acumulativo de exclusión fotográfica")
    parser.add_argument("--park-audit", type=Path, help="Acta de las dos exportaciones de parques de desarrollo")
    args = parser.parse_args()
    prepare(args.profile, args.destino, literal_refinement=args.evidencia_literal, exclusions=args.exclusions,
            park_audit=args.park_audit, visual_grounding=args.cotejo_visual,
            automatic_visual_grounding=args.cotejo_automatico)
