import os
import shutil
import tempfile


def write_output_pair(output_dir: str, files: tuple[tuple[str, str], ...]) -> None:
    os.makedirs(output_dir, exist_ok=True)
    staging_dir = tempfile.mkdtemp(prefix=".keyremap-", dir=output_dir)
    replaced: list[tuple[str, str | None]] = []
    retain_staging = False
    try:
        staged: list[tuple[str, str, str | None]] = []
        for index, (name, text) in enumerate(files):
            output_path = os.path.join(output_dir, name)
            staged_path = os.path.join(staging_dir, f"{index}.new")
            with open(staged_path, "w", encoding="utf-8") as output_file:
                output_file.write(text)
            backup_path = None
            if os.path.exists(output_path):
                backup_path = os.path.join(staging_dir, f"{index}.backup")
                shutil.copy2(output_path, backup_path)
            staged.append((output_path, staged_path, backup_path))

        try:
            for output_path, staged_path, backup_path in staged:
                os.replace(staged_path, output_path)
                replaced.append((output_path, backup_path))
        except (OSError, KeyboardInterrupt) as exc:
            rollback_errors: list[str] = []
            for output_path, backup_path in reversed(replaced):
                try:
                    if backup_path is None:
                        os.unlink(output_path)
                    else:
                        os.replace(backup_path, output_path)
                except OSError as rollback_exc:
                    rollback_errors.append(f"{output_path}: {rollback_exc}")
            if rollback_errors:
                retain_staging = True
                raise OSError(
                    f"Could not replace output files: {exc}. Rollback failed: "
                    f"{'; '.join(rollback_errors)}. Recovery files retained in {staging_dir}."
                ) from exc
            raise
    finally:
        if not retain_staging:
            shutil.rmtree(staging_dir)
