"""Independent primary-chain verification and rill-only contrast on D0."""

import concurrent.futures
import sys
from pathlib import Path

from study import job

HILLS = (143, 149, 793)
if __name__ == "__main__":
    main, root = (Path(x).resolve() for x in sys.argv[1:])
    (root / "mixed").symlink_to(main / "mixed", target_is_directory=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        tasks = []
        for hill in HILLS:
            src = main / "D0" / str(hill)
            dst = root / "D0" / str(hill)
            dst.mkdir(parents=True)
            (dst / "fractions").write_bytes((src / "fractions").read_bytes())
            tasks.append(pool.submit(job, root, "D0", hill))
        assert not sum(t.result() for t in tasks)
