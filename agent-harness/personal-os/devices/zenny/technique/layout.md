# Layout and light

Read before the first plan. At thumbnail size trace a three-value map. Give the focal shape an uninterrupted edge against a different value. Compare negative wedges on both sides. Reserve the tightest detail and peak light for a small area. Test the horizon at eye height, establish one vanishing point per family of parallel receding edges and scale intervals by depth. Check proportions against a known head, door, joint or wheel.

Keep light direction and cast-shadow direction coherent. Contact shadows are sharpest at the contact. Separate local hue from illumination. Let a warm source shift the lit planes and the sky influence the shadows. A rim belongs only where the light can reach a silhouette. Reflected light stays below directly lit values. Glaze with sparse low-opacity paths. Soften a lost edge with neighboring colors and reduce haze contrast before increasing saturation. Check the thumbnail again before committing detail.

## Live type in a vector recipe

Keep an unlettered SVG as the shared plate. Add these optional fields to
a vector recipe for a new edition. Use distinct IDs for new groups.
Plan the line breaks around meaning, silhouette and the available pause
between lines. Leave the entire Vietnamese vowel and its marks together.

```json
{
  "typography": {
    "styles": {
      "display": {
        "family": "Noto Serif", "size": 96, "weight": 400,
        "italic": true, "fill": "#172a32", "tracking": -0.015,
        "wordSpacing": 0.04, "leading": 1.27
      }
    },
    "blocks": [
      {
        "id": "film", "style": "display", "text": "Nhịp\nchuông",
        "box": [52, 75, 370, 250], "align": "left",
        "vertical": "middle", "nudge": [-2, 0]
      }
    ]
  },
  "palette": {"#172a32": "#123847"}
}
```

- Give each role one installed family, a positive size in SVG user units
  and a #RRGGBB fill. Weight defaults to 400 (100 through 900 in steps of
  100), italic to false. Tracking and extra word spacing default to zero.
  Both are in em, as is the baseline interval `leading` (default 1.2).
- Each box holds x, y, width and height in root user units. Align left,
  center or right and set vertical to top, middle or bottom. Defaults are
  left and top. A numeric `baseline` fixes the first baseline at an absolute
  y instead of using vertical alignment. Useful for labels on one row with
  different accents or descenders. Final `nudge` moves both axes. Check for
  overshoot when overriding alignment or nudging.
- Inkscape measures each full NFC line including its bearings. Each style
  shrinks uniformly to fit the most constrained block in that recipe.
  A long caption can therefore shrink every caption. Try a shorter line or
  another role. Compare the effective size, baseline, predicted ink boxes
  and vertical gaps under `typography` with the final Inkscape bounds and
  PNGs. Negative gaps flag overlapping vertical ranges. Look at the actual
  accents before deciding to increase leading.
- Each line stays editable as SVG text. Check local font availability and
  glyphs before delivery. Inkscape may substitute fonts on a different host.
  Re-render there and check the actual title at small size and supporting
  text at reading size. Preserve sources and font licenses with the project.
- Palette changes apply simultaneously to exact six-digit hexadecimal
  fill, stroke and stop-color attributes, including the new type. Use
  shared paint swatches deliberately. Reserve distinct source colors for
  marks that need to change independently.
