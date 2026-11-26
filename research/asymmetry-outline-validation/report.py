"""Render the fresh validation and its reference-label attrition."""
from collections import Counter

from study import ROOT, read, sha
from score import summarize


def bracket(value, limits):
    return f"{value:.1%} [{limits[0]:.1%}, {limits[1]:.1%}]"


def main():
    path = ROOT / "protocol.json"
    protocol = read(path)
    result = read(ROOT / "results.json")
    if result["protocolSha256"] != sha(path):
        raise ValueError("Results use a different protocol")
    for name, expected in result["blindReplySha256"].items():
        if sha(ROOT / "reviews" / name) != expected:
            raise ValueError(f"Blind review changed: {name}")
    metrics = result["metrics"]
    photos = result["photos"]
    print("# Fresh-photo validation of code-only asymmetry\n")
    if metrics is None:
        print("Too few photos per answer passed the independent review to score the fixed rule.\n")
    else:
        ba = bracket(metrics["balancedAccuracy"], metrics["intervals95"]["balancedAccuracy"])
        coverage = bracket(metrics["coverage"], metrics["intervals95"]["coverage"])
        gate = "passed" if metrics["passed"] else "fell short of"
        print(f"The fixed rule got **{metrics['correct']}/{metrics['scorable']} correct** and "
              f"**{ba} balanced accuracy**. It {gate} the development gate. "
              f"Coverage was {coverage}. Brackets give 95% intervals.\n")
    print("## Frozen rule and fresh cohort\n")
    print(f"The decision threshold was **{protocol['threshold']:.8f}** mirror loss. It was fitted "
          f"once to the {protocol['trainingN']} usable outlines in #57’s 48-photo asymmetry benchmark, "
          "then fixed before blind review. The #57 outline extractor was reused. An unusable "
          "outline yields an abstention. [Frozen protocol](protocol.json)\n")
    print("The candidate pool came from rows after #57’s first 5,000 in the same public archive. "
          "Patients in those rows and the earlier 30-photo pilot were excluded, and the new sample "
          "used one photo per patient. The original #57 filters left six eligible patients for "
          "the different class. Before review, minimum contrast and size were widened to 4 and "
          "2.5 mm, and archive asymmetry cutoffs to ≤0.18 and ≥0.35. "
          "Isolated Claude Sonnet 5.5 vision calls saw shuffled contact sheets with anonymous handles. "
          "Only agreements with the archive label entered the scored set. "
          "[Blind reviews](reviews/) · [Per-photo evidence](results.json)\n")
    print("| Archive label | Candidates | Confirmed | Reviewer disagreed | Reviewer could not assess |")
    print("|---|---:|---:|---:|---:|")
    for answer, label in (("no", "Similar"), ("yes", "Different")):
        group = [p for p in photos if p["archiveAnswer"] == answer]
        confirmed = sum(p["confirmed"] for p in group)
        unclear = sum(p["blindReview"]["answer"] == "cannot_assess" for p in group)
        print(f"| {label} | {len(group)} | {confirmed} | {len(group) - confirmed - unclear} | {unclear} |")
    print(f"\nUsable code outlines across all {len(photos)} candidates, including reviewer exclusions, "
          f"numbered **{result['outlineUsableAllCandidates']}/{len(photos)}**.\n")
    print("## Scoring\n")
    if metrics is not None:
        majority = metrics["majority"]
        answered = sum(row["prediction"] != "cannot assess" for row in photos if row["confirmed"])
        print(f"The majority-answer baseline got {majority['correct']}/{majority['scorable']} "
              "right and 50.0% balanced accuracy. An abstention counts as incorrect. "
              "A pass requires at least 70% balanced accuracy and more correct answers than the baseline.\n")
        print(f"The fixed rule answered {answered}/{metrics['scorable']} confirmed photos "
              f"and got {metrics['correct']} of those answers right.\n")
    elif all(result["confirmedPerAnswer"].get(label) for label in ("no", "yes")):
        small = summarize([(row["archiveAnswer"], row["prediction"]) for row in photos if row["confirmed"]])
        balance = bracket(small["balancedAccuracy"], small["intervals95"]["balancedAccuracy"])
        print(f"For context, the fixed rule got {small['correct']}/{small['scorable']} right, "
              f"with {balance} descriptive balanced accuracy and {small['coverage']:.1%} coverage. "
              "The original gate requires eight confirmed photos per class, so these numbers are exploratory.\n")
    counts = Counter((row["archiveAnswer"], row["prediction"]) for row in photos if row["confirmed"])
    print("| Confirmed label | Predicted similar | Predicted different | Code abstained |")
    print("|---|---:|---:|---:|")
    for answer, label in (("no", "Similar"), ("yes", "Different")):
        print(f"| {label} | {counts[answer, 'no']} | {counts[answer, 'yes']} | {counts[answer, 'cannot assess']} |")
    if (ROOT / "missed-outlines.png").is_file():
        print("\n## Outline audit\n")
        print("Three of the five errors were abstentions from outline quality checks. "
              "The two wrong answers also expose a limit of threshold adjustment. "
              "V007, a similar-sided narrow spot, scored 0.1330 mirror loss. "
              "V034, a different-sided spot whose contour misses part of the visible edge, scored 0.1061. "
              "The rule assigns higher scores to different-sided spots, so no single threshold "
              "can classify both cases correctly using these masks. "
              "[Raw crops and contours](missed-outlines.png)\n")
    trace_path = ROOT / "trace-audit.json"
    if trace_path.is_file():
        audit = read(trace_path)
        agreement = audit["spearmanAgainstArchive"]
        print("## Diagnostic comparison with human-traced outlines\n")
        print(f"On {len(audit['cases'])} existing development crops with usable human traces, applying "
              f"the same mirror-loss calculation to the two outlines changed the threshold decision "
              f"on {audit['thresholdDisagreements']} crops. This includes "
              f"{audit['thresholdDisagreementsHistoricallyAccepted']} of "
              f"{audit['historicallyAccepted']} historically accepted automatic outlines. "
              f"Rank correlation with the archive’s software score was {agreement['humanMirrorLoss']:.2f} "
              f"for the human-traced contours and {agreement['automaticMirrorLoss']:.2f} for automatic "
              "contours. The automatic correlation includes rejected outlines for a paired comparison. "
              "This checks sensitivity to the contour and agreement with an archive score. "
              "[Paired scores](trace-audit.json)\n")
    trace_review = ROOT / "trace-review/results.json"
    if trace_review.is_file():
        review = read(trace_review)
        print(f"A separate blind vision review could assess {review['scorable']}/{len(review['rows'])} "
              "of the same traced development crops. The reviewer saw only the original crops. "
              "Both sets of outlines used the same fixed threshold.\n")
        print("| Outline | Similar correct | Different correct |")
        print("|---|---:|---:|")
        for field, label in (("humanMirrorLoss", "Human trace"),
                             ("automaticMirrorLoss", "Automatic, ignoring QC for comparison"),
                             ("automaticWithQC", "Automatic, with historical QC")):
            group = review["summary"][field]
            print(f"| {label} | {group['similar']['correct']}/{group['similar']['total']} | "
                  f"{group['different']['correct']}/{group['different']['total']} |")
        print("\nOnly three different-sided crops were scorable. The contour helped on two of "
              "those, while the human-traced rule still missed four similar-sided cases. This is "
              "a development diagnostic. [Blind labels and paired decisions](trace-review/results.json)\n")
    print("\nThe ISIC sample was enriched for clear archive scores and reviewed by a vision model.")
    ph2_path = ROOT / "ph2-results.json"
    if ph2_path.is_file():
        ph2 = read(ph2_path)
        stats = ph2["metrics"]
        balance = bracket(stats["balancedAccuracy"], stats["intervals95"]["balancedAccuracy"])
        print("\n## External test on PH² dermoscopy\n")
        print(f"The frozen rule got **{stats['correct']}/{stats['scorable']} correct**, "
              f"with **{balance} balanced accuracy** and **{stats['coverage']:.0%} coverage**. "
              f"The majority baseline got {ph2['majority']['correct']}/{stats['scorable']} right. "
              "The input was a fixed 128-pixel RGB thumbnail with the original aspect ratio. "
              "PH² grade 0 maps to similar. Grades 1 and 2 map to different. "
              "The benchmark used the supplied asymmetry annotations and a pinned JPEG mirror. "
              "It did not use expert masks. [PH² dataset](https://www.fc.up.pt/addi/ph2%20database.html) · "
              "[Per-photo evidence](ph2-results.json)\n")
        print("| Expert grade | Predicted similar | Predicted different | Code abstained |")
        print("|---|---:|---:|---:|")
        for grade, row in ph2["byGrade"].items():
            print(f"| {grade} | {row['no']} | {row['yes']} | {row['cannot assess']} |")
        print("\nThe result measures transfer to dermoscopy, a different imaging setup from both "
              "ISIC archive crops and user phone uploads.")
    mask_path = ROOT / "ph2-mask-audit.json"
    if mask_path.is_file():
        masks = read(mask_path)
        print("\n## PH² expert-mask comparison\n")
        print("The complete PH² research copy supplied matching original BMP photos and expert outlines "
              "for all 200 cases. Its asymmetry annotation file matched the earlier JPEG mirror byte "
              "for byte. The automatic and expert contours used the same thumbnail dimensions and "
              "unchanged cutoff. [Complete PH² research copy](https://www.kaggle.com/datasets/kliuiev/ph2databaseaddi) · "
              "[Paired evidence](ph2-mask-audit.json)\n")
        print("| Contour | Correct | Balanced accuracy (95% interval) | Coverage |")
        print("|---|---:|---:|---:|")
        for name, label in (("automaticLoss", "Automatic with quality checks"), ("expertLoss", "Expert mask")):
            row = masks["metrics"][name]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | {row['coverage']:.0%} |")
        print(f"\nWith expert masks the score’s threshold-free AUROC was {masks['expertAucAll']:.3f} "
              "across all 200 cases. Within the subset that passed automatic outline quality checks, "
              f"AUROC was {masks['matchedAuc']['automaticLoss']:.3f} on automatic contours and "
              f"{masks['matchedAuc']['expertLoss']:.3f} on expert contours. That subset excludes "
              "all automatic abstentions. Providing expert masks closes part of the performance gap "
              "while leaving the fixed rule below the 70% balanced-accuracy target.")
    axis_path = ROOT / "axis-search-results.json"
    if axis_path.is_file():
        axes = read(axis_path)
        ph2 = axes["ph2"]
        print("\n## Search for perpendicular reflection axes\n")
        print("The searched score tries 90 orientations through the mask centroid. For each orientation "
              "it uses the larger mismatch from the two perpendicular folds, then keeps the smallest "
              "such mismatch. It separated tilted ellipses from one-axis teardrops at all four "
              "synthetic rotations. The new threshold was fitted only on #57’s development cases. "
              "[Synthetic scores and paired results](axis-search-results.json)\n")
        print("| PH² result | Balanced accuracy | Coverage |")
        print("|---|---:|---:|")
        for key, label in (("searchedLoss", "Searched axes with expert outline"),
                           ("automaticSearchedLoss", "Searched axes with automatic outline")):
            row = ph2["metrics"][key]
            print(f"| {label} | {row['balancedAccuracy']:.1%} | {row['coverage']:.0%} |")
        print(f"\nOn the same expert masks, threshold-free AUROC was {ph2['searchedAuc']:.3f} "
              f"for searched axes, {ph2['fixedAxesBilinearAuc']:.3f} for fixed axes with the same "
              f"bilinear sampling, and {ph2['originalAuc']:.3f} for the original method. "
              "The PH² cohort had already been used for diagnosis of the original method, so this "
              "comparison is exploratory.\n")
        row = axes["isicExploratory"]["metrics"]
        print(f"On the small ISIC review set, the searched rule got {row['correct']}/{row['scorable']} right "
              f"at {row['balancedAccuracy']:.1%} balanced accuracy. Only seven different-sided photos "
              "were confirmed, below the minimum for a validation pass.")
    grabcut_path = ROOT / "grabcut-results.json"
    if grabcut_path.is_file():
        grabcut = read(grabcut_path)
        print("\n## Alternative outline extraction\n")
        print("The GrabCut extractor uses central contrast to place foreground seeds, then uses "
              "color to separate the spot from surrounding skin. It rejects candidates when two "
              "seed strengths produce different outlines. The original mirror-loss cutoff was "
              "held fixed. Both evaluation sets had been used in earlier experiments. "
              "[Per-photo results](grabcut-results.json)\n")
        print("| Cohort | Correct | Balanced accuracy (95% interval) | Coverage |")
        print("|---|---:|---:|---:|")
        for key, label in (("ph2", "PH² dermoscopy"), ("isic", "ISIC blind-reviewed crops")):
            row = grabcut[key]["metrics"]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | {row['coverage']:.1%} |")
        paired = grabcut["ph2"]["pairedMedianIoU"]
        print(f"\nAmong PH² outlines that GrabCut accepted, median overlap with the expert mask "
              f"was {paired['grabcut']:.3f} for GrabCut and {paired['original']:.3f} for the "
              "previous extractor on the same photos.")
    trained_path = ROOT / "trained-outline-results.json"
    if trained_path.is_file():
        trained = read(trained_path)
        print("\n## Outline extractor trained on expert masks\n")
        print("A 32-tree pixel classifier used local color, contrast and position to estimate the "
              "outline. For PH², each image was predicted in a fold excluded from training. "
              "Patient identities were unavailable. For ISIC, the model trained only on PH². "
              "The original asymmetry threshold was fixed for both. [Per-photo results](trained-outline-results.json)\n")
        print("| Cohort | Correct | Balanced accuracy (95% interval) | Coverage |")
        print("|---|---:|---:|---:|")
        for key, label in (("ph2", "PH² out of fold"), ("isic", "ISIC transfer")):
            row = trained[key]["metrics"]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | {row['coverage']:.1%} |")
        overlap = trained["medianIoU"]
        print(f"\nAcross the 200 PH² photos, median overlap with the expert mask was "
              f"{overlap['forest']:.3f} for the trained extractor and {overlap['original']:.3f} for "
              "the original extractor. This includes proposals rejected by the outline quality checks.")
    smooth_path = ROOT / "smoothed-shape-results.json"
    if smooth_path.is_file():
        smooth = read(smooth_path)
        print("\n## Symmetry after smoothing the contour\n")
        print("This variant suppresses small edge details before applying the original mirror-loss "
              "calculation. The smoothing radius scales with the outline area. The cutoff was fitted "
              "only on the #57 development outlines. No outline quality criteria changed. "
              "[Scores and preprocessing](smoothed-shape-results.json)\n")
        print("| Cohort and contour | Correct | Balanced accuracy (95% interval) | Coverage |")
        print("|---|---:|---:|---:|")
        for label, row in (
            ("PH² automatic", smooth["ph2"]["automaticMetrics"]),
            ("PH² expert", smooth["ph2"]["expertMetrics"]),
            ("ISIC automatic", smooth["isic"]["metrics"]),
        ):
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | {row['coverage']:.1%} |")
        print(f"\nOn the same PH² expert masks, threshold-free AUROC was "
              f"{smooth['ph2']['expertAuc']:.3f} after smoothing and "
              f"{smooth['ph2']['originalExpertAuc']:.3f} for the original score. Both cohorts "
              "were reused for this diagnostic.")
    combined_path = ROOT / "smoothed-extractor-results.json"
    if combined_path.is_file():
        combined = read(combined_path)
        print("\n## Smoothing with alternative automatic outlines\n")
        print("The smoothed score and its #57-fitted cutoff were applied to GrabCut and to the trained "
              "pixel classifier. Within each extractor, all outline acceptance decisions matched "
              "its original run. [Paired correctness and per-photo results](smoothed-extractor-results.json)\n")
        print("| Extractor | Cohort | Correct | Balanced accuracy (95% interval) | Coverage |")
        print("|---|---|---:|---:|---:|")
        for extractor, name in (("grabcut", "GrabCut"), ("forest", "Trained pixel classifier")):
            for cohort, label in (("ph2", "PH²"), ("isic", "ISIC")):
                row = combined["extractors"][extractor][cohort]["metrics"]
                balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
                print(f"| {name} | {label} | {row['correct']}/{row['scorable']} | {balance} | {row['coverage']:.1%} |")
    phone_path = ROOT / "phone/results.json"
    if phone_path.is_file():
        phone = read(phone_path)
        counts = phone["confirmedCounts"]
        cohort = len(phone["photos"])
        print("\n## Fresh clinical phone photos\n")
        print(f"Two separate blind reviews agreed on a visible symmetry label for "
              f"{counts['similar'] + counts['different']}/{cohort} photos. "
              f"Of those, {counts['similar']} were similar-sided and {counts['different']} "
              "were different-sided. The photos came from distinct PAD-UFES-20 patients with no overlap "
              "with #57’s phone appendix. The thresholds and full-image preprocessing were fixed before "
              "review. [Protocol](phone/protocol.json) · [Results](phone/results.json) · "
              "[PAD-UFES-20 dataset](https://data.mendeley.com/datasets/zr7vgbcyr2/1)\n")
        print("| Score | Overall outline coverage | Correct on reviewed set | Balanced accuracy (95% interval) |")
        print("|---|---:|---:|---:|")
        for key, label in (("original", "Original"), ("smoothed", "Smoothed")):
            values = phone["results"][key]
            row = values["descriptive"]
            coverage = f"{values['answeredOverall']}/{cohort}"
            correct = f"{row['correct']}/{row['scorable']}" if row else "—"
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"]) if row else "—"
            print(f"| {label} | {coverage} | {correct} | {balance} |")
        if not phone["minimumMet"]:
            print("\nThe phone set fell below eight confirmed photos per class. These are descriptive "
                  "results. They cannot establish a validation pass.")
        else:
            majority = max(counts.values())
            passes = [key for key, value in phone["results"].items()
                      if value["descriptive"]["balancedAccuracy"] >= .70
                      and value["descriptive"]["correct"] > majority]
            print(f"\nAlways choosing the majority answer got {majority} photos right. " +
                  (f"The {', '.join(passes)} score passed the 70% gate and beat that baseline."
                   if passes else "Neither score reached 70% and beat that baseline."))
    localization_path = ROOT / "phone/localization/results.json"
    if localization_path.is_file():
        local = read(localization_path)
        print("\n## Phone photos with a known spot location\n")
        print(f"A separate blind reviewer supplied a usable spot box for {local['localized']}/72 photos, "
              f"including {local['localizedConfirmed']}/21 photos with agreed symmetry labels. The crop "
              "centered on that box and added surrounding skin using a fixed 2.5× crop rule. Neither "
              "asymmetry cutoff was refitted. This tests spot-location assistance. The boxes do not "
              "come from an on-device detector. [Protocol](phone/localization/protocol.json) · "
              "[Paired results](phone/localization/results.json)\n")
        print("| Outline from localized crop | Score | Answered across all photos | Correct on agreed photos | Balanced accuracy (95% interval) |")
        print("|---|---|---:|---:|---:|")
        for key, name in (("summary", "Original extractor"), ("grabcutExploratory", "GrabCut")):
            for method, label in (("original", "Original"), ("smoothed", "Smoothed")):
                values = local[key][method]
                row = values["cropped"]
                balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
                print(f"| {name} | {label} | {values['croppedAnswersAll']}/72 | "
                      f"{row['correct']}/{row['scorable']} | {balance} |")
        print("\nThe GrabCut comparison was exploratory and used this same cohort after the original "
              "crop test. The seven different-sided photos still fall short of the validation minimum. "
              "An independent evaluation with realistic spot-location input remains outstanding.")
    stress_path = ROOT / "phone/localization/framing-stress.json"
    if stress_path.is_file():
        stress = read(stress_path)
        print("\n## Sensitivity to rough framing\n")
        print("The localized GrabCut and smoothed-score pipeline was rerun on the same photos with "
              "the spot box shifted by a quarter of its longer side in eight directions or "
              "resized by ±20%. The threshold stayed fixed. These are simulated framing errors "
              "around reviewer boxes. [Fixed perturbations and paired predictions](phone/localization/framing-stress.json)\n")
        print(f"Of {stress['originalAnswered']} photos answered with the exact reviewer box, "
              f"{stress['allVariantsSameAsOriginal']} retained the same answer under all ten changes. "
              f"On {stress['anyOppositeOfOriginal']} photos, at least one change flipped the answer "
              "between similar and different. Other changes sometimes caused an abstention.\n")
        print("| Perturbation | Answered across all photos | Correct on agreed photos | Balanced accuracy |")
        print("|---|---:|---:|---:|")
        for variant, row in stress["metrics"].items():
            print(f"| {variant} | {row['answered']}/72 | {row['correct']}/{row['scorable']} | "
                  f"{row['balancedAccuracy']:.1%} |")
        vote = stress["exploratoryConsensus"]
        print(f"\nAn exploratory vote across all eleven views required at least eight votes for the "
              f"same definite answer. It answered {vote['answered']}/72 photos and got "
              f"{vote['correct']}/{vote['scorable']} right at {vote['balancedAccuracy']:.1%} balanced "
              "accuracy. This reused the data from the framing test.")
    learner_path = ROOT / "direct-archive-results.json"
    if learner_path.is_file():
        learner = read(learner_path)
        parts = learner["partitions"]
        print("\n## Direct learning from the archive photos\n")
        print(f"The pixel model used {parts['train']} photos for training, {parts['calibrate']} for "
              f"threshold calibration and {parts['test']} for internal testing. Patients were split "
              "before training. The reserved holdout stayed untouched. Training used continuous "
              "archive asymmetry scores plus an auxiliary classification loss for extreme scores. "
              "Each prediction used the full frame and averaged four rotations. "
              "The pixel model always gives an answer. "
              "[Evaluation and provenance](direct-archive-results.json)\n")
        print("| Cohort | Correct | Balanced accuracy (95% interval) | Majority baseline |")
        print("|---|---:|---:|---:|")
        cohorts = [(label, learner[key]) for key, label in (
            ("internal", "Patient-disjoint archive extremes"),
            ("isic", "Separately reviewed ISIC"), ("phone", "Reviewed phone photos"),
        )]
        external_path = ROOT / "direct-archive-ph2-results.json"
        if external_path.is_file():
            external = read(external_path)
            if external["archiveRunSha256"] != sha(learner_path):
                raise ValueError("PH² transfer does not match the frozen archive run")
            cohorts.append(("PH² expert labels", external))
        for label, dataset in cohorts:
            row = dataset["metrics"]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | "
                  f"{dataset['majorityCorrect']}/{row['scorable']} |")
        print("\nThe archive result evaluates agreement with software labels. The two reviewed "
              "cohorts are small and each has seven different-sided photos.")
    backbone_path = ROOT / "transfer-backbone-results.json"
    if backbone_path.is_file():
        pretrained = read(backbone_path)
        if pretrained["priorExperimentSha256"] != sha(learner_path):
            raise ValueError("The pretrained experiment uses a different comparison run")
        print("\n## ImageNet features with framing augmentation\n")
        print("This variant uses full-frame images and a frozen MobileNetV3 Small backbone. "
              "Its trainable head saw both original and reframed training photos. No spot position "
              "or contour entered the model. Patient partitions and external examples matched the "
              "earlier direct learner. [Model documentation](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html) · "
              "[Results](transfer-backbone-results.json)\n")
        print("| Cohort | Correct | Balanced accuracy (95% interval) | Majority baseline |")
        print("|---|---:|---:|---:|")
        for key, label in (("internal", "Patient-disjoint archive extremes"),
                           ("isic", "Separately reviewed ISIC"), ("phone", "Reviewed phone photos"),
                           ("ph2", "PH² expert labels")):
            dataset = pretrained[key]
            row = dataset["metrics"]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | "
                  f"{dataset['majorityCorrect']}/{row['scorable']} |")
        print("\nThe backbone and augmentation changed together. These paired results measure the "
              "variant as a whole. The cohorts had been used to diagnose the earlier direct model.")
    calibration_path = ROOT / "expert-calibration-results.json"
    if calibration_path.is_file():
        calibration = read(calibration_path)
        if any(sha(ROOT / name) != checksum for name, checksum in calibration["inputSha256"].items()):
            raise ValueError("A frozen model prediction file changed")
        print("\n## Calibrating the direct models with expert annotations\n")
        print("The two image models stayed frozen. The experiment recalibrated each model’s cutoff "
              "and fitted a two-score logistic combination using only PH² expert labels. PH² results "
              "are out of fold by photo ID. The reviewed phone and ISIC cases did not enter fitting. "
              "No crop, box, or outline was supplied. [Fitted parameters and per-photo evidence](expert-calibration-results.json)\n")
        print("| Cohort | Direct cutoff | Pretrained cutoff | Combined | Majority correct |")
        print("|---|---:|---:|---:|---:|")
        for key, label in (("ph2", "PH² expert labels"), ("isic", "Reviewed ISIC"),
                           ("phone", "Reviewed phone photos")):
            results = calibration[key]
            values = [f"{row['correct']}/{row['scorable']} ({row['balancedAccuracy']:.1%})"
                      for row in results["metrics"].values()]
            print(f"| {label} | {' | '.join(values)} | {results['baseline']} |")
        ranks = calibration["ph2"]["frozenModelAuc"]
        print(f"\nCells show correct answers and balanced accuracy. On PH², the original logits "
              f"had AUROC {ranks['direct']:.3f} for the small model and {ranks['pretrained']:.3f} for "
              "the pretrained model. Calibrating the cutoff improved the pretrained model’s PH² "
              "classification on this diagnostic. The phone and ISIC sets each have seven confirmed "
              "different-sided photos and remain exploratory.")
    direct_phone_path = ROOT / "direct-phone/results.json"
    if direct_phone_path.is_file():
        evaluation = read(direct_phone_path)
        if evaluation["protocolSha256"] != sha(direct_phone_path.parent / "protocol.json"):
            raise ValueError("Direct-model phone protocol changed")
        counts = evaluation["counts"]
        similar, different = counts.get("no", 0), counts.get("yes", 0)
        total = len(evaluation["photos"])
        print("\n## Fresh phone validation of frozen direct models\n")
        print(f"Two isolated blind reviews agreed on {similar} similar-sided and {different} different-sided "
              f"photos among {total} new PAD-UFES-20 patients. Both reviews said cannot assess on "
              f"{evaluation['ungradableBoth']} photos. Model predictions were sealed before either "
              "review. Each model used the full photo. [Frozen protocol](direct-phone/protocol.json) · "
              "[Predictions and per-photo evidence](direct-phone/results.json)\n")
        print("| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered across all photos | Answered on photos both reviewers could not assess |")
        print("|---|---:|---:|---:|---:|")
        for arm, name in (("direct", "Original direct learner"), ("combined", "Expert-calibrated combination"),
                          ("selective", "Combination with abstention")):
            row = evaluation["results"][arm]
            stats = row["scores"]
            accuracy = f"{stats['correct']}/{stats['scorable']}" if stats else "—"
            balance = bracket(stats["balancedAccuracy"], stats["intervals95"]["balancedAccuracy"]) if stats else "—"
            print(f"| {name} | {accuracy} | {balance} | {row['answeredOverall']}/{total} | "
                  f"{row['answeredUngradable']}/{evaluation['ungradableBoth']} |")
        passed = [arm for arm, row in evaluation["results"].items() if row.get("passed")]
        if min(similar, different) < 8:
            print("\nThe minimum of eight examples per class was unmet. Results are descriptive.")
        elif passed:
            print(f"\nArms meeting the predeclared development gate — {', '.join(passed)}. "
                  "The gate uses point estimates and the majority-answer comparison.")
        else:
            print(f"\nNo arm passed the development gate. The majority answer got "
                  f"{max(similar, different)}/{similar + different} correct.")
    adaptation_path = ROOT / "phone-adaptation-results.json"
    if adaptation_path.is_file():
        adaptation = read(adaptation_path)
        if any(sha(ROOT / name / "results.json") != value for name, value in adaptation["inputHashes"].items()):
            raise ValueError("Phone adaptation review source changed")
        print("\n## Separate phone-trained symmetry and quality models\n")
        print("The model used only full-frame image features and the earlier archive model’s score. "
              "Two heads learned visible symmetry and whether a photo could be assessed. Each "
              "patient was evaluated in a fold excluded from fitting. Both phone cohorts were "
              "used for development. [Per-photo held-out predictions](phone-adaptation-results.json)\n")
        print("| Method | Correct on agreed photos | Balanced accuracy (95% interval) | Coverage on agreed photos |")
        print("|---|---:|---:|---:|")
        pooled = adaptation["pooled"]
        for key, label in (("forced", "Symmetry head alone"), ("gated", "Symmetry with quality check")):
            row = pooled[key]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | {row['coverage']:.1%} |")
        quality = pooled["quality"]
        print(f"\nThe majority baseline got {pooled['majorityCorrect']}/{pooled['forced']['scorable']} "
              f"correct. The quality head rejected {pooled['bothUngradable'] - quality['acceptedBothUngradable']}"
              f"/{pooled['bothUngradable']} photos that both reviewers could not assess, and also "
              f"rejected {pooled['forced']['scorable'] - quality['acceptedAgreed']}"
              f"/{pooled['forced']['scorable']} photos with agreed labels. The two heads have "
              "yet to pass together. The symmetry score needs confirmation on fresh patients.")
    adaptation_test = ROOT / "phone-adaptation-validation/results.json"
    if adaptation_test.is_file():
        test = read(adaptation_test)
        if test["protocolSha256"] != sha(adaptation_test.parent / "protocol.json"):
            raise ValueError("Adapted model test protocol changed")
        counts = test["counts"]
        similar, different = counts.get("no", 0), counts.get("yes", 0)
        total = len(test["photos"])
        print("\n## Fresh confirmation of the phone-trained models\n")
        print(f"The two heads were fit on the previous 192 patients, then frozen before collecting "
              f"two independent visual reviews for {total} new patients. Reviewers agreed on "
              f"{similar} similar-sided and {different} different-sided photos. Images went directly "
              "to the models without location input. [Protocol](phone-adaptation-validation/protocol.json) · "
              "[Per-photo evidence](phone-adaptation-validation/results.json)\n")
        print("| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered overall | Answered on photos neither reviewer could assess |")
        print("|---|---:|---:|---:|---:|")
        for key, label in (("direct", "Archive-only direct"), ("forced", "Phone-trained symmetry"),
                           ("gated", "Phone-trained symmetry with quality check")):
            row = test["results"][key]
            score = row["scores"]
            correct = f"{score['correct']}/{score['scorable']}" if score else "—"
            balance = bracket(score["balancedAccuracy"], score["intervals95"]["balancedAccuracy"]) if score else "—"
            print(f"| {label} | {correct} | {balance} | {row['answeredOverall']}/{total} | "
                  f"{row['answeredUngradable']}/{test['ungradableBoth']} |")
        passing = [key for key, entry in test["results"].items() if entry.get("passed")]
        print(f"\nThe majority baseline got {max(similar, different)}/{similar + different} correct. "
              + (f"Arms passing the development gate — {', '.join(passing)}."
                 if passing else "No arm passed the development gate."))
    joint_path = ROOT / "joint-phone-results.json"
    if joint_path.is_file():
        joint = read(joint_path)
        if any(sha(ROOT / cohort / "results.json") != value for cohort, value in joint["provenance"].items()):
            raise ValueError("Joint model reference evidence changed")
        print("\n## Learning all three answers together\n")
        print("A single classifier learned similar, different, and cannot assess using the same "
              "full-photo features as the separate heads. Each exam held out either a patient "
              "fold or a complete phone cohort. Reviewer disagreements were excluded from fitting. "
              "[Per-photo held-out predictions](joint-phone-results.json)\n")
        print("| Held-out unit | Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered when both reviewers abstained |")
        print("|---|---|---:|---:|---:|")
        for key, split in (("patientFolds", "Patient fold"), ("cohortHoldout", "Entire cohort")):
            group = joint[key]
            for name, label in (("joint", "Joint three-choice head"), ("forced", "Symmetry head alone"),
                                ("gated", "Separate quality and symmetry heads")):
                row = group["models"][name]
                score = row["graded"]
                balance = bracket(score["balancedAccuracy"], score["intervals95"]["balancedAccuracy"])
                print(f"| {split} | {label} | {score['correct']}/{group['agreed']} | {balance} | "
                      f"{row['answeredUngradable']}/{group['ungradable']} |")
        print(f"\nThe majority answer got {joint['patientFolds']['majority']} of "
              f"{joint['patientFolds']['agreed']} agreed photos right. These are development results "
              "on previously examined cohorts.")


    gemma_path = ROOT / "gemma-photo-quality/scores.json"
    if gemma_path.is_file():
        gemma = read(gemma_path)
        for path, key in (
            (gemma_path.parent / "plan.json", "planSha256"),
            (gemma_path.parent / "replies.jsonl", "repliesSha256"),
            (adaptation_test, "referenceSha256"),
        ):
            if sha(path) != gemma[key]:
                raise ValueError(f"Gemma quality gate evidence changed: {path}")
        print("\n## Chrome Gemma 4 as a photo-quality check\n")
        print("Gemma 4 reviewed all 120 previously examined phone photos offline, with the image "
              "before the visibility prompt. The phone-trained symmetry predictions stayed fixed. "
              "Abstentions counted as misses on agreed photos. "
              "[Plan](gemma-photo-quality/plan.json) · [Scores](gemma-photo-quality/scores.json) · "
              "[Offline replies](gemma-photo-quality/replies.jsonl)\n")
        print("| Model | Correct on agreed photos | Balanced accuracy (95% interval) | Answered overall | Answered on photos neither reviewer could assess |")
        print("|---|---:|---:|---:|---:|")
        total = sum(gemma["qualityAnswers"].values())
        for arm, label in (
            ("majority", "Majority answer"),
            ("forced", "Phone-trained symmetry"),
            ("gated", "Symmetry with learned quality check"),
            ("gemmaGate", "Symmetry with Gemma 4 quality check"),
        ):
            row = gemma["comparisons"][arm]
            balance = bracket(row["balancedAccuracy"], row["intervals95"]["balancedAccuracy"])
            print(f"| {label} | {row['correct']}/{row['scorable']} | {balance} | "
                  f"{row['answeredOverall']}/{total} | "
                  f"{row['answeredBothUnassessable']}/{gemma['bothUnassessable']} |")
        passed = gemma["comparisons"]["gemmaGate"]["passedSymmetryThreshold"]
        if passed:
            print("\nThe Gemma-gated model reached the symmetry threshold in this exploratory "
                  "test. It still needs confirmation on new patients.")
        else:
            print("\nThe Gemma-gated model missed the 70% balanced accuracy threshold.")


    confidence_path = ROOT / "confidence-results.json"
    if confidence_path.is_file():
        confidence = read(confidence_path)
        if any(sha(ROOT / cohort / "results.json") != value
               for cohort, value in confidence["provenance"].items()):
            raise ValueError("Shape confidence reference evidence changed")
        print("\n## Using shape confidence to abstain\n")
        print("Each fit held out one entire PAD-UFES-20 cohort. The shape classifier abstained "
              "when the absolute logit was below the stated cutoff. Abstentions counted as "
              "misses on reviewer-agreed images. [Scores by cohort](confidence-results.json)\n")
        print("| Cutoff | Correct on agreed images | Balanced accuracy (95% interval) | Answered when neither reviewer could assess |")
        print("|---|---:|---:|---:|")
        for row in confidence["pooled"]:
            agreed = row["agreed"]
            balance = bracket(agreed["balancedAccuracy"], agreed["intervals95"]["balancedAccuracy"])
            print(f"| {row['margin']} | {agreed['correct']}/{agreed['scorable']} | {balance} | "
                  f"{row['answeredUnassessable']}/{row['bothUnassessable']} |")
        print("\nThis exploratory sweep used previously reviewed cohorts. Shape confidence "
              "alone still accepted most unassessable images at cutoffs that cleared 70%.")


    boundary_path = ROOT / "boundary-quality-results.json"
    if boundary_path.is_file():
        boundary = read(boundary_path)
        if sha(confidence_path) != boundary["shapePredictionsSha256"]:
            raise ValueError("Boundary quality predictions changed")
        print("\n## Using the automatic outline to check visibility\n")
        print("GrabCut estimated an outline from each full PAD-UFES-20 image. The quality "
              "check tested whether the outline was stable across two seed strengths and "
              "compared the color gradient along the boundary with nearby skin. "
              "The held-out shape predictions stayed fixed. [Per-image results](boundary-quality-results.json)\n")
        print("| Visibility requirement | Correct on agreed images | Balanced accuracy | Answered when neither reviewer could assess |")
        print("|---|---:|---:|---:|")
        for row in boundary["pooled"]:
            agreed = row["agreed"]
            cutoff = row["cutoff"]
            label = ("None" if cutoff is None else "Stable outline" if cutoff == 0
                     else f"Stable outline and boundary gradient ≥ {cutoff:g}× nearby skin")
            print(f"| {label} | {agreed['correct']}/{agreed['scorable']} | "
                  f"{agreed['balancedAccuracy']:.1%} | "
                  f"{row['answeredUnassessable']}/{row['bothUnassessable']} |")
        print("\nThe visibility requirements reduced answers on unassessable images, "
              "but each brought balanced accuracy below 70%. The outline extractor most "
              "often rejected images because the two seed strengths yielded different outlines.")


    framing_path = ROOT / "full-frame-stability-results.json"
    if framing_path.is_file():
        framing = read(framing_path)
        if sha(confidence_path) != framing["baselineSha256"]:
            raise ValueError("Full-frame stress test baseline changed")
        print("\n## Framing stability of the full-image model\n")
        print("The test applied quarter-turns, reflection, and three smaller placements of "
              "the full image within the model input. No image content was cropped. Each "
              "fit excluded the entire test cohort. [Per-image results](full-frame-stability-results.json)\n")
        print("| View | Original training | Framing-augmented training | Original model answers changed | Augmented model answers changed |")
        print("|---|---:|---:|---:|---:|")
        for name, label in (
            ("original", "Original"), ("quarterTurn", "Quarter-turn"), ("mirror", "Mirror"),
            ("centeredSmaller", "Smaller, centered"), ("upperLeft", "Smaller, upper left"),
            ("lowerRight", "Smaller, lower right"), ("agreeAcrossViews", "Unanimous across views"),
        ):
            before = framing["metrics"][name]
            after = framing["augmentedMetrics"][name]
            print(f"| {label} | {before['agreed']['balancedAccuracy']:.1%} | "
                  f"{after['agreed']['balancedAccuracy']:.1%} | "
                  f"{before['changedFromOriginal']} | {after['changedFromOriginal']} |")
        consensus = framing["augmentedMetrics"]["agreeAcrossViews"]
        print(f"\nRequiring agreement across all augmented-model views still yielded answers on "
              f"{consensus['answeredUnassessable']}/{consensus['bothUnassessable']} images that "
              "neither reviewer could assess. This stress test uses synthetic reframing of existing "
              "images. It does not measure repeat captures or changes in camera angle.")


    repeats_path = ROOT / "repeat-captures/results.json"
    if repeats_path.is_file():
        repeats = read(repeats_path)
        if sha(framing_path) != repeats["baselineSha256"] or sha(
            repeats_path.parent / "photos.json"
        ) != repeats["repeatPhotosSha256"]:
            raise ValueError("Repeat capture evidence changed")
        print("\n## Real repeat captures of the same lesion\n")
        print("The public PAD-UFES-20 metadata identified one additional capture of each "
              "eligible lesion. Both captures stayed outside the fitting cohorts. "
              "Agreement measures repeatability. The additional images do not have independent "
              "shape or visibility reviews. [Pair evidence](repeat-captures/results.json)\n")
        print("| Training | Same answer across both captures | Same answer when reviewers agreed on the original |")
        print("|---|---:|---:|")
        pairs = repeats["pairs"]
        agreed = [row for row in pairs if row["answer"]]
        for key, label in (("original", "Original framing"), ("augmented", "Varied framing")):
            both = sum(a == b for a, b in (row["predictions"][key] for row in agreed))
            print(f"| {label} | {repeats['agreement'][key]}/{len(pairs)} | {both}/{len(agreed)} |")


    repeat_training_path = ROOT / "repeat-captures/repeat-training.json"
    if repeat_training_path.is_file():
        training = read(repeat_training_path)
        if sha(repeats_path) != training["referenceSha256"]:
            raise ValueError("Repeat training reference evidence changed")
        print("\n## Training for agreement across real captures\n")
        print("The model penalized score differences between real repeat captures of "
              "the same training lesion. Each test cohort and its repeat captures stayed "
              "outside fitting. [Per-cohort and per-image results](repeat-captures/repeat-training.json)\n")
        print("| Training | Balanced accuracy on agreed originals | Identical answers across real pairs |")
        print("|---|---:|---:|")
        for arm, label in (("baseline", "Original images"), ("repeatTraining", "Real-pair consistency")):
            row = training["pooled"][arm]
            print(f"| {label} | {row['accuracyOnOriginal']['balancedAccuracy']:.1%} | "
                  f"{row['agreedPairs']}/{row['pairs']} |")
        print("\nThe consistency penalty did not improve pooled repeatability. This "
              "exploratory test uses the same three cohorts as the previous framing tests.")


    combined_path = ROOT / "combined-visibility-results.json"
    if combined_path.is_file():
        visibility = read(combined_path)
        if sha(boundary_path) != visibility["boundaryEvidenceSha256"]:
            raise ValueError("Combined visibility input changed")
        print("\n## Combining image features and automatic outline evidence\n")
        print("Both quality models held out one entire cohort per fit. The second model "
              "also used automatic outline availability, boundary contrast, and rejection "
              "reasons. Both used the same fixed shape predictions. Abstentions counted as "
              "misses. [Per-cohort and per-image results](combined-visibility-results.json)\n")
        print("| Quality cutoff | Image features balanced accuracy | With outline balanced accuracy | Unassessable answered by image features | Unassessable answered with outline |")
        print("|---|---:|---:|---:|---:|")
        for base, extra in zip(visibility["pooled"]["image"], visibility["pooled"]["combined"]):
            print(f"| {base['cutoff']} | {base['agreed']['balancedAccuracy']:.1%} | "
                  f"{extra['agreed']['balancedAccuracy']:.1%} | "
                  f"{base['answeredUnassessable']}/{base['bothUnassessable']} | "
                  f"{extra['answeredUnassessable']}/{extra['bothUnassessable']} |")
        print("\nNeither quality model reached 70% pooled balanced accuracy at the tested cutoffs.")


    averaged_path = ROOT / "repeat-captures/averaged-views.json"
    if averaged_path.is_file():
        averaged = read(averaged_path)
        if (averaged["baselineSha256"] != sha(framing_path)
                or averaged["repeatPhotosSha256"] != sha(repeats_path.parent / "photos.json")):
            raise ValueError("Averaged repeat capture evidence changed")
        print("\n## Averaging predictions across views of one photo\n")
        print("The model averaged logits from the original, mirrored, and three smaller "
              "full-image views. It evaluated each real capture independently. "
              "[Per-pair predictions](repeat-captures/averaged-views.json)\n")
        print("| Model | Same answer across both captures | Correct original answer and same answer on repeat |")
        print("|---|---:|---:|")
        pairs = averaged["pairs"]
        agreed = [row for row in pairs if row["answer"]]
        for arm, label in (
            ("original", "Original training"), ("originalAveraged", "Original training, averaged views"),
            ("augmented", "Varied framing training"),
            ("augmentedAveraged", "Varied framing training, averaged views"),
        ):
            correct_and_stable = sum(row["predictions"][arm] == [row["answer"]] * 2 for row in agreed)
            print(f"| {label} | {averaged['agreement'][arm]}/{len(pairs)} | "
                  f"{correct_and_stable}/{len(agreed)} |")
        print("\nOnly the original captures had independent reviews. A stable answer on a "
              "repeat capture does not establish that its outline was assessable.")
        print("\n| Original review | Original model agreement | Averaged model agreement |")
        print("|---|---:|---:|")
        for label, selected in (
            ("Same definite answer", agreed),
            ("Neither reviewer could assess", [row for row in pairs if row["bothUngradable"]]),
            ("Reviewers disagreed", [row for row in pairs if not row["answer"] and not row["bothUngradable"]]),
        ):
            counts = []
            for arm in ("original", "originalAveraged"):
                identical = sum(a == b for a, b in (row["predictions"][arm] for row in selected))
                counts.append(f"{identical}/{len(selected)}")
            print(f"| {label} | {' | '.join(counts)} |")
        print("\n| Reference on original | Both outputs matched the reference, original model | Both outputs matched the reference, averaged model |")
        print("|---|---:|---:|")
        for target, label in (("no", "Similar sides"), ("yes", "Different sides")):
            selected = [row for row in agreed if row["answer"] == target]
            counts = [
                sum(row["predictions"][arm] == [target, target] for row in selected)
                for arm in ("original", "originalAveraged")
            ]
            print(f"| {label} | {counts[0]}/{len(selected)} | {counts[1]}/{len(selected)} |")


    confirmation_path = ROOT / "confirmation-results.json"
    if confirmation_path.is_file():
        confirmation = read(confirmation_path)
        if confirmation["reviewPlanSha256"] != sha(ROOT / "confirmation-review-plan.json"):
            raise ValueError("Confirmation review plan changed")
        print("\n## Frozen confirmation on 200 new patients\n")
        print("Predictions were frozen before two separate blinded model review passes. "
              "Abstentions counted as misses on images with reviewer agreement. "
              "[Confirmation evidence](confirmation-results.json)\n")
        print("| Images | Model | Correct on agreed images | Balanced accuracy (95% interval) | Answered when neither review could assess |")
        print("|---|---|---:|---:|---:|")
        for group, title in (
            ("allPrimaries", "All primary captures"), ("singleCapturePrimaries", "Single-capture stratum"),
            ("repeatCapturePrimaries", "Repeat stratum, primary"), ("repeatCaptures", "Repeat stratum, second capture"),
        ):
            for arm, name in (("shape", "Shape only"), ("candidate", "With visibility check")):
                row = confirmation["images"][group][arm]
                score = row["scores"]
                correct = f"{score['correct']}/{score['scorable']}" if score else "—"
                balance = bracket(score["balancedAccuracy"], score["intervals95"]["balancedAccuracy"]) if score else "—"
                print(f"| {title} | {name} | {correct} | {balance} | "
                      f"{row['answeredNeitherCouldAssess']}/{row['neitherCouldAssess']} |")
        print("\n| Model | Same definite answer on real pairs | Both predictions correct on pairs with definite reviews for both captures |")
        print("|---|---:|---:|")
        for arm, name in (("shape", "Shape only"), ("candidate", "With visibility check")):
            row = confirmation["repeatCapture"][arm]
            print(f"| {name} | {row['sameDefinitePrediction']}/{row['pairs']} | "
                  f"{row['bothCorrectOnAgreedPairs']}/{row['bothReviewerAgreed']} |")


if __name__ == "__main__":
    main()
