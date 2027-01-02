# Comparing alternatives at delivery size

State a question the picture can answer. For instance, does a viewer see the
face before the glowing architecture at phone size? Choose comparable exports
and a deliberate exception to the reference, such as a warm lamp in a cool
scene. Change one cause if feasible. Keep the editable branches.

Use [Production](production.md), `art produce FILE SHA256` or
`zenny_art_produce` with the recipe path and digest. Replace the example paths
and digests with verified local PNGs. The pinned Python needs Pillow, NumPy
and OpenCV.

```json
{
  "operation": "compare",
  "inputs": {
    "old": {"path": "D:/Work/old.png", "sha256": "OLD_DIGEST"},
    "trial": {"path": "D:/Work/trial.png", "sha256": "TRIAL_DIGEST"},
    "guide": {"path": "D:/Work/guide.png", "sha256": "GUIDE_DIGEST"}
  },
  "order": ["trial", "guide", "old"],
  "reference": "guide",
  "width": 320,
  "ground": "f7f3ea",
  "intent": "Separate the face from the lit tower",
  "focus": [0.35, 0.1, 0.51, 0.36],
  "protected": [418, 98, 477, 144],
  "blind": true
}
```

Only operation and inputs are required. The default width is the smaller of
320 and the narrowest source width. Specify an integer width that fits every
source. For icons use the actual icon width. Order defaults to the received
input order. Specify every key exactly once to make it portable. The first
non-reference row is the comparison baseline. A reference may differ in size.
Run again on a second ground for translucent art. The default is 808080.

For a blind review send only **board.png** and the question. Choose the order
yourself. Labels A, B, C follow that order. Record the first read before
opening **observations.json** for the answerKey. The board hides intent,
input names, roles, original sizes and protected detail. Visible signatures,
framing and recognizable content can still reveal identity. Keep the recipe,
notes and source paths private.

## Reading the board

* View at 100%. Examine the delivery column first. Look for accidental
  tangencies, lost overlaps, competing highlights and changes of expression.
  These previews assume sRGB. For a print or HDR decision also review the
  color-managed original. Use single stills from motion proofs for a cut,
  then watch the sequence at speed.
* Three equal ranges of Lab lightness show the broad value structure.
  The shape mask uses alpha at half coverage when transparency reaches that
  threshold. Otherwise Otsu's split selects the light or dark mass opposite
  the border majority. The selected side can flip between variants. Check
  the caption and actual silhouette before interpreting a shifted centroid.
* Teal maps broad Lab gradients after blur. Amber shows excess fine gradient
  strength. Both can respond to color changes. A normalized focus rectangle
  [left, top, right, bottom] compares its area with its share of contrast.
  A high share can come from noise. Check whether edges actually support the
  gesture. When no contrast exists the share is null.
* Equal-width color chips show up to eight representative colors by coverage
  sampling and k-means refinement. Read estimated fractions in the JSON.
  Look at the painting to confirm small but important accents. Signed
  minusReference deltas describe shifts in lightness, chroma and edges.
  Only the brief and visual review can decide whether the shift helps.
* Protected coordinates use original pixels with right and bottom excluded.
  All non-reference canvases must match in size. Exact counts and bounds
  compare decoded RGBA including hidden RGB, using 16-bit little-endian
  channels and multiplying 8-bit samples by 257. The crop shown on the board
  is enlarged or reduced for viewing. A reference uses the focus detail
  instead. A match says nothing about layer content or pixels outside the box.

Record what visibly improved and what was lost, the rejected option, the
source hashes and the smallest next change. Preserve the successful region
and compare again. Use [critique](critique.md) for a deeper review. Keep a
hypothesis separate from an owner statement and from a permanent preference.

## Find a change and preserve the decision

Use aligned candidates on a common delivery grid. Add these fields to a
comparison recipe, using your own normalized left, top, right, bottom boxes.

```json
{"regions":{"wing":[0.32,0.4,0.48,0.59],"sky":[0.68,0.1,0.75,0.2]},
 "changes":true,"flipPpd":60}
```

Without flipPpd, changes uses Lab76. A positive flipPpd requests LDR FLIP on
sRGB proofs and enables changes. Use the display's pixels per degree of
visual angle, or name the viewing assumption. This is a spatial calculation
so nearby edits can influence a region outside the edit. Read protectedChanged
separately for exact pixel preservation on the source. The board omits
change guides when blind. Inspect the revealed board and observations.json
after writing your first impression. Regions record mean Lab and adjacent
horizontal and vertical contrast on 16 lightness levels. Compare at the same
size and ground. Changes in texture may come from scale or lighting.

In an art note with comparison set to the board revision, add studyRegion
with an exact region name and optionally pickedInput with the preferred
non-reference input key. Omit the choice for an undecided reading. Name
the reason and a counterexample in observation. The verified job image or
chosen revision must appear on the board. Recall and related recover the
region readings along with the original decision. No preference is inferred.

## Test a stated intention

For example, add these fields to a compare recipe with width 480.

```json
{
  "regions":{"face":[0.3,0.1,0.7,0.5],"sky":[0.7,0,1,0.5],
             "ink":[0.45,0.3,0.48,0.33],"paper":[0.1,0.1,0.15,0.15]},
  "critique":{"subject":"face","quiet":["sky"],"widths":[120],
              "proofs":["gray","deutan","protan"],"pairs":[["ink","paper"]],
              "cropAspect":1,"swatches":{"ink":"153943","paper":"fff2cf"}}
}
```

Use normalized bounds for regions. Measure protected pixels separately in
original coordinates. Open board.png before reading observations.json.
Blind hides the questions and guides from the board. The private JSON
retains the answer key. Read rows[].critique.questions, then compare
newQuestions and noLongerTriggered on alternatives. Competing edges use
mean blurred Lab gradients at each size. A clear rim light can be intentional.
Choose flat patches for median luminance ratios. The color simulations
approximate two endpoint conditions and do not certify accessibility.
cropStudy proposes an inscribed viewport in display pixels that keeps the
most subject and cuts the least boundary detail. Inspect what it leaves out.
roleColors reports nearest named Lab swatches. directionBitChanges compares
horizontal and vertical luminance signs. Neither determines taste.
