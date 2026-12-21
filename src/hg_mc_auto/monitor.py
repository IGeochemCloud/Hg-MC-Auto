from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Set, Union

from .export_monitor import wait_for_stable_file
from .quality_control import QCPacket, packets_from_result_file


SUPPORTED_RESULT_EXTENSIONS = {".json", ".csv", ".xlsx", ".xls"}


def changed_result_files(
    directory: Union[str, Path],
    seen: Optional[Dict[str, int]] = None,
) -> List[Path]:
    """Return result files whose modification time changed since the last scan."""
    state = seen if seen is not None else {}
    changed: List[Path] = []
    for path in sorted(Path(directory).iterdir()):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_RESULT_EXTENSIONS:
            continue
        modified_ns = path.stat().st_mtime_ns
        key = str(path.resolve())
        if state.get(key) != modified_ns:
            state[key] = modified_ns
            changed.append(path)
    return changed


def monitor_results(
    directory: Union[str, Path],
    *,
    element: str = "hg",
    interval: float = 2.0,
    once: bool = False,
) -> Iterator[QCPacket]:
    """Poll a result directory and yield a packet for each new file or update."""
    seen: Dict[str, int] = {}
    while True:
        for path in changed_result_files(directory, seen):
            if not wait_for_stable_file(path, timeout=max(10.0, interval * 5)):
                # The writer may still be exporting; let a later poll retry it.
                seen.pop(str(path.resolve()), None)
                continue
            yield from packets_from_result_file(path, element=element)
        if once:
            return
        time.sleep(interval)