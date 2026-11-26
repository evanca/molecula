# Independent review of the on-device asymmetry experiments

The reference key and offline model did not see equivalent inputs. Issue #59 used a contact sheet with thumbnails up to 242 pixels on the long edge and asked the reviewer to inspect the intended center spot. The replication also used thumbnails but asked for a single identifiable target anywhere in the frame. The offline model received individual full photos. These differences could affect which spot the reviewer uses and whether its outline is visible. Their effect has yet to be measured.

The source long edge had a median of 822 pixels. The sheet generator downsized 159 of 163 images, including 49 of 50 that both passes found unassessable and 74 of 76 with an agreed definite answer. Downsizing was widespread in both groups. These counts measure the input difference and do not show whether it changed any review decision.

Among the 50 images that both passes marked unassessable, both written reasons mentioned hair for 23, contrast for 17, and blur for 2. These are overlapping literal word counts from the saved reasons. They describe what the review model cited, with no independent confirmation that those factors caused the abstentions.

As a sensitivity check, v3Nano scored 68.5% balanced accuracy on the 98 definite labels from review pass 1 and 61.3% on the 99 definite labels from pass 2. The agreed key gave 67.7% on 76 photos. Both alternate keys also fall below 70%. These checks leave the frozen #59 result intact.

An adjudication of this mismatch would keep the existing predictions sealed, review one full image at a time in separate shuffled orders, and use the same target wording across cohorts. Reviewers would have no access to previous labels or model outputs. No new reviews were made for this audit.

[Issue #59 results](RESULTS.md) · [Replication](replication/RESULTS.md)
