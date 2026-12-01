import hashlib
import os


def verify_case(case_id, case_dir, all_case_ids, sub_track_count):
    errors = []
    names = []
    sub_tracks_found = 0

    if not os.path.isdir(case_dir):
        errors.append("missing_dir:" + case_dir)
    else:
        for root, dirs, files in os.walk(case_dir):
            dirs[:] = sorted(d for d in dirs if d != ".git")
            sub_tracks_found += sum(1 for d in dirs if d.startswith("SubTrack_"))
            for name in files:
                names.append(os.path.relpath(os.path.join(root, name), case_dir))
        names.sort()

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
