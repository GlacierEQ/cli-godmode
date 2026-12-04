import hashlib
import os


def _collect_inventory(case_dir):
    names = []
    sub_tracks_found = 0
    for root, dirs, files in os.walk(case_dir):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        sub_tracks_found += sum(1 for d in dirs if d.startswith("SubTrack_"))
        for name in files:
            names.append(os.path.relpath(os.path.join(root, name), case_dir))
    names.sort()
    return names, sub_tracks_found


def verify_case(case_id, case_dir, all_case_ids, sub_track_count, sub_track_dirs=None):
    errors = []
    if not os.path.isdir(case_dir):
        names, sub_tracks_found = [], 0
        errors.append("missing_dir:" + case_dir)
    else:
        names, sub_tracks_found = _collect_inventory(case_dir)

    if not names:
        errors.append("empty_inventory")

    digest = hashlib.sha256("\n".join(names).encode("utf-8")).hexdigest()
    foreign_refs = [
        name
        for name in names
        for other in all_case_ids
        if other != case_id and other in name
    ]
    if foreign_refs:
        errors.append("foreign_refs:" + str(len(foreign_refs)))

    if sub_track_dirs is not None:
        sub_tracks_found = sum(1 for track_dir in sub_track_dirs if os.path.isdir(track_dir))
    if sub_tracks_found != sub_track_count:
        errors.append(
            "sub_track_mismatch:declared="
            + str(sub_track_count)
            + ":found="
            + str(sub_tracks_found)
        )

    return {
        "status": "FAILED" if errors else "VERIFIED",
        "case_id": case_id,
        "file_count": len(names),
        "digest": digest,
        "foreign_refs": foreign_refs,
        "sub_tracks_declared": sub_track_count,
        "sub_tracks_found": sub_tracks_found,
        "errors": errors,
    }
