"""Límites de los cinco lanzadores visuales DQ-DEV 6.7 a 6.11, sin arrancar contenedores."""
import importlib

import pytest


@pytest.fixture
def comando_visual(tmp_path):
    """Construye argumentos para inspección local, sin usar Docker ni dependencias del host."""
    for name in ("pilot", "images", "model", "site"):
        (tmp_path / name).mkdir()
    auth = tmp_path / "auth.json"
    auth.write_text("{}")

    def construir(launcher, mode="validate"):
        run = tmp_path / mode
        run.mkdir()
        return launcher.docker_command(
            mode=mode, pilot=tmp_path / "pilot", authorization=auth,
            images=tmp_path / "images", model=tmp_path / "model",
            xgrammar_site=tmp_path / "site", run_root=run,
        )

    return construir


@pytest.fixture(params=range(7, 12), ids=lambda version: f"dq-dev-6.{version}")
def launcher(request):
    return importlib.import_module(f"scripts.run_dq_dev6{request.param}_visual_docker")


def test_isolated_triton_and_readonly_container(launcher, comando_visual):
    args = comando_visual(launcher)
    assert "/tmp:rw,noexec,nosuid,nodev,size=4g" in args
    assert "/run/dq66-triton:rw,exec,nosuid,nodev,size=256m" in args
    assert "TRITON_CACHE_DIR=/run/dq66-triton/cache" in args
    assert args[args.index("--network") + 1] == "none"
    assert "--read-only" in args
    assert args[args.index("--cap-drop") + 1] == "ALL"


def test_worker_and_gpu_policy(launcher, comando_visual):
    check = comando_visual(launcher)
    execute = comando_visual(launcher, "execute")
    assert "--gpus" not in check
    assert execute[3:5] == ["--gpus", "all"]
    name = launcher.__name__.split(".")[-1].removesuffix("_docker")
    worker = f"/workspace/integrated/scripts/{name}_container.py"
    assert worker in check and worker in execute


def test_only_output_is_writable(launcher, comando_visual):
    for mode in ("validate", "execute"):
        args = comando_visual(launcher, mode)
        mounts = [args[i + 1] for i, flag in enumerate(args) if flag == "-v"]
        assert len(mounts) == 10
        assert sum(m.endswith(":rw") for m in mounts) == 1
        assert all(m.endswith((":ro", ":rw")) for m in mounts)


@pytest.mark.parametrize("version, digest", [
    (8, "3375d1da19b3e10c714d2e7eb4eb133bcdeb2308f917acd6ea737917fe1b9b61"),
    (9, "89bb12820e78af29d1ca4ac82a8ead3efcdbd027166c8b1a9ccd04e05f1a7c89"),
    (10, "879fb4760798988d2bee725b7e3909e0a3d58134ab021f715bce640c430f895d"),
    (11, "6b227ad95e0f1c88d2e12ce1ae6ef88dc54e2b15ef7d59c511aae2d4629c77e2"),
])
def test_predecessor_cannot_be_authorized_again(version, digest):
    module = importlib.import_module(f"scripts.run_dq_dev6{version}_visual_docker")
    assert digest in module.CONSUMED
