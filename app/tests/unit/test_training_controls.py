"""Phase 06: checkpoint resume, seeded runs, artifact authz."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
import torch
from torch.utils.data import DataLoader, TensorDataset

from cifar_cnn.models.simple_cnn import SimpleCNN
from cifar_cnn.training.authz import ArtifactWriteDenied, assert_artifact_write_allowed
from cifar_cnn.training.checkpoint import CheckpointManager, atomic_torch_save
from cifar_cnn.training.config import ConfigValidationError, ControlledTrainConfig
from cifar_cnn.training.controlled import controlled_train_loop, seed_everything
from cifar_cnn.training.trainer import build_optimizer


def _loader(n: int = 32, batch_size: int = 8) -> DataLoader:
    x = torch.randn(n, 3, 32, 32)
    y = torch.randint(0, 10, (n,))
    return DataLoader(TensorDataset(x, y), batch_size=batch_size, shuffle=False)


def test_config_validation_rejects_bad_identity() -> None:
    with pytest.raises(ConfigValidationError):
        ControlledTrainConfig(identity="hacker").validate()


def test_config_validation_rejects_unknown_model() -> None:
    with pytest.raises(ConfigValidationError):
        ControlledTrainConfig(model="ResNet99").validate()


def test_load_improved_full_config() -> None:
    from cifar_cnn.training.config import load_controlled_config

    cfg = load_controlled_config("app/configs/train/improved_full.yaml")
    assert cfg.model == "ImprovedCNN"
    assert cfg.train_augment is True
    assert cfg.epochs == 40
    assert cfg.export_state_dict == "model_best.pth"


def test_load_transfer_stage_configs() -> None:
    from cifar_cnn.training.config import load_controlled_config

    s1 = load_controlled_config("app/configs/train/transfer_stage1.yaml")
    s2 = load_controlled_config("app/configs/train/transfer_stage2.yaml")
    assert s1.model == "ResNet18CIFAR"
    assert s1.pretrained is True
    assert s1.freeze_mode == "backbone"
    assert s1.normalize == "imagenet"
    assert s2.freeze_mode == "none"
    assert s2.optimizer == "sgd"


def test_load_improved_boost_config() -> None:
    from cifar_cnn.training.config import load_controlled_config

    cfg = load_controlled_config("app/configs/train/improved_boost.yaml")
    assert cfg.model == "ImprovedCNN"
    assert cfg.cutout is True
    assert cfg.scheduler == "cosine"
    assert cfg.label_smoothing == 0.05
    assert cfg.optimizer == "adamw"
    assert cfg.weight_decay > 0
    assert cfg.init_weights is not None


def test_load_transfer_gpu_configs() -> None:
    from cifar_cnn.training.config import load_controlled_config

    s1 = load_controlled_config("app/configs/train/transfer_stage1_gpu.yaml")
    s2 = load_controlled_config("app/configs/train/transfer_stage2_gpu.yaml")
    assert s1.device == "cuda"
    assert s2.device == "cuda"
    assert s1.scheduler == "cosine"
    assert s2.scheduler == "cosine"
    assert s2.cutout is True


def test_train_augment_includes_cutout_when_enabled() -> None:
    from torchvision.transforms import RandomErasing

    from cifar_cnn.data.transforms import build_train_augment_transform

    tf = build_train_augment_transform(cutout=True, cutout_p=0.5)
    assert RandomErasing in [type(t) for t in tf.transforms]


def test_unauthorized_mutation_denied(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "app" / "artifacts").mkdir(parents=True)
    (tmp_path / "app" / "models").mkdir(parents=True)
    assert_artifact_write_allowed("app/artifacts/run/x.pt", identity="training", cwd=tmp_path)
    with pytest.raises(ArtifactWriteDenied):
        assert_artifact_write_allowed("app/models/cnn_model.pth", identity="training", cwd=tmp_path)
    with pytest.raises(ArtifactWriteDenied):
        assert_artifact_write_allowed("../outside.pt", identity="training", cwd=tmp_path)


@pytest.mark.parametrize("identity", ["training", "eval", "release"])
@pytest.mark.parametrize(
    "target",
    [
        "app/src/cifar_cnn/models/champion.py",
        "app/scripts/train.py",
        "app/configs/train/baseline.yaml",
        "app/tests/unit/test_x.py",
        "backend/src/cifar_cnn/api/app.py",
        "backend/scripts/docker_build.py",
        "backend/configs/serve/api.prod.yaml",
        "backend/tests/security/test_x.py",
        "frontend/index.html",
        "src/cifar_cnn/x.py",
        "tests/unit/test_x.py",
        "backend/deploy/docker/Dockerfile",
        "backend/infra/terraform/envs/prod/main.tf",
        "backend/security/sca-allowlist.txt",
        ".github/workflows/ci-pr.yml",
    ],
)
def test_code_trees_are_never_writable(tmp_path: Path, identity: str, target: str) -> None:
    with pytest.raises(ArtifactWriteDenied):
        assert_artifact_write_allowed(target, identity=identity, cwd=tmp_path)


@pytest.mark.parametrize(
    "target",
    ["app/models/cnn_model.pth", "backend/models/bundles/simple_cnn-1.0.2/model.onnx"],
)
def test_release_identity_may_write_model_artifacts(tmp_path: Path, target: str) -> None:
    assert_artifact_write_allowed(target, identity="release", cwd=tmp_path)


@pytest.mark.parametrize("identity", ["training", "eval"])
@pytest.mark.parametrize(
    "target", ["app/models/cnn_model.pth", "backend/models/bundles/x/model.onnx"]
)
def test_only_release_identity_may_write_models(
    tmp_path: Path, identity: str, target: str
) -> None:
    with pytest.raises(ArtifactWriteDenied):
        assert_artifact_write_allowed(target, identity=identity, cwd=tmp_path)


def test_atomic_checkpoint_replace(tmp_path: Path) -> None:
    path = tmp_path / "app" / "artifacts" / "c.pt"
    path.parent.mkdir(parents=True)
    atomic_torch_save({"ok": 1}, path)
    assert path.is_file()
    assert not path.with_name(path.name + ".tmp").exists()


def test_checkpoint_resume_and_best_restore(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    art = tmp_path / "app" / "artifacts" / "ctrl"
    loader = _loader()
    cfg = ControlledTrainConfig(
        epochs=2,
        smoke_max_batches=2,
        log_every_n_batches=1,
        artifact_dir=str(art),
        early_stop_patience=5,
        scheduler="none",
        run_id="resume-a",
        seed=0,
    )
    model = SimpleCNN()
    result = controlled_train_loop(model, loader, cfg, valloader=loader)
    assert result.last_checkpoint and Path(result.last_checkpoint).is_file()
    assert result.best_checkpoint and Path(result.best_checkpoint).is_file()

    # Resume from last and train one more epoch.
    model2 = SimpleCNN()
    cfg2 = replace(
        cfg,
        epochs=3,
        resume_from=result.last_checkpoint,
        run_id="resume-b",
        artifact_dir=str(art / "resume"),
    )
    result2 = controlled_train_loop(model2, loader, cfg2, valloader=loader)
    assert result2.resumed_from_epoch == 1
    assert result2.epochs_trained >= 1

    # Best-model restoration: manager restores weights that match saved best.
    mgr = CheckpointManager(art, identity="training", cwd=tmp_path)
    fresh = SimpleCNN()
    opt = build_optimizer(fresh)
    state = mgr.restore(result.best_checkpoint, model=fresh, optimizer=opt)
    assert "model_state_dict" in state
    x = torch.randn(1, 3, 32, 32)
    with torch.no_grad():
        # model was restored to best at end of first loop
        assert torch.allclose(model(x), fresh(x))


def test_seeded_runs_match_within_tolerance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    loader = _loader(n=48, batch_size=8)

    def run_once(run_id: str) -> list[float]:
        seed_everything(123)
        model = SimpleCNN()
        # Identical init: re-seed then reconstruct
        seed_everything(123)
        model = SimpleCNN()
        cfg = ControlledTrainConfig(
            epochs=2,
            smoke_max_batches=3,
            log_every_n_batches=1,
            artifact_dir=str(tmp_path / "app" / "artifacts" / run_id),
            seed=123,
            scheduler="none",
            early_stop_patience=10,
            run_id=run_id,
            deterministic=True,
        )
        result = controlled_train_loop(model, loader, cfg, valloader=loader)
        return [row["val_loss"] for row in result.history]

    a = run_once("seed-a")
    b = run_once("seed-b")
    assert len(a) == len(b) == 2
    for x, y in zip(a, b, strict=True):
        assert abs(x - y) <= 1e-5
