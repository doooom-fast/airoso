# Which measured roof forms may be built: the rule

Written on 2026-12-03 BEFORE it was applied to the fitted forms (roof_forms.fronting.json) and to PLAYBOX Codex's
roof audit; roof_forms_compare.py applies it and writes roof_forms.compare.json. R5's looks are in
roof_forms.aerial_looks.json.

Since then two things moved under it, and the rule itself did not: the plan's footprints became DRCOG's native rings
and the fit was rerun on them (lidar_roof_job.md), and PLAYBOX Codex reissued its audit in the same rings (roof-levels.csv,
sha256 d8e4af89...aa50eb83), which supersedes its first issue. The rule is applied to those, unchanged; one roof the
first issue passed (drcog318656) fails R4 against the reissue, and is held.

A roof-level polygon's PITCHED form (shed, gable, hip) is "measured well enough to build" only when ALL of these hold.
Every number is [invented] unless it says whose it is.

R1  tools/lidar_roof_forms.py chose shed, gable_long, gable_short or hip for it, the form is valid by the tool's own
    rule, and its slope is 5 degrees or more (5 degrees is PLAYBOX Codex's own divide between low-slope and pitched).
R2  the fit holds the roof: residual 0.35 m or less, 90 % or more of the roof points kept by the trimmed fit, and at
    least 50 roof points.
R3  PLAYBOX Codex's independent audit of the same polygon calls it "pitched" or "multi-facet pitched", its height
    verdict is "agree", and it carries no hold or review note.
R4  the two measurements agree on the slope: a shed within 2 degrees of the audit's dominant plane; a gable or hip
    within 3 degrees of BOTH the audit's dominant and second planes, the second holding 18 % or more of the samples
    (the audit's own multi-facet floor).
R5  the 2022 aerial, looked at, does not contradict the form (the ridge where the fit puts it, no second roof on it).

A FLAT roof is confirmed by both when the tool chose flat, or a shed or gable under 5 degrees, with a residual of
0.5 m or less (the tool's own GOOD_RMS_M), AND the audit calls it flat/low-slope with verdict "agree" and no hold.
The fall of a low-slope roof is recorded, not built: it stands flat.

Everything else stays HELD: the tool's "poor" and "parts", a roof the tool could not measure (vegetation, too few
points, no ground, no roof), any disagreement between the two measurements, any audit hold.
