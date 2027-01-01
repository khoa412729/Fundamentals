# Shot assembly

Use a **cut** production recipe with local named inputs. Each input in the
actual file needs an absolute path and its lowercase SHA-256. Here is an
edit decision list to complete with the corresponding inputs.

```json
{
  "operation": "cut", "width": 1280, "height": 720, "fps": 24,
  "shots": [
    {"input":"wide","duration":2,"crop":[0,0.1,0.8,0.8],"panTo":[0.2,0.1]},
    {"input":"action","in":0.5,"duration":3},
    {"input":"wide","duration":2.5,"fade":0.5}
  ],
  "audioOffset": 2
}
```

* Supply **wide** (PNG), **action** (MP4 or MOV) and optionally **sound**
  (a nonempty PCM WAV). Omit audioOffset without sound. Every shot can use
  a still or the first video stream of a self-contained local movie.
  Reuse an input for multiple trims. Use even width and height.
* All times are seconds. **in** trims from the head of a movie. Duration
  and incoming fade round to frames at the requested rate. The overlap
  subtracts from total duration, giving seven seconds in this example.
  Each dissolve blends display RGB between adjacent shots with Pillow.
  Avoid overlapping two dissolves in the same part of a shot. Cut on
  motion where a blend leaves two faces or hands. Match the screen
  direction and eye line. A dissolve into a neutral detail can let an
  impact decay before a change of location.
* Optional **crop** uses normalized left, top, width, height with a
  top-left origin. **panTo** moves the same window linearly to the final
  left and top. Use **mirror** true for horizontal reversal after framing
  only if text, handedness and light direction permit. Remaining space
  is padded. For smooth pans start at higher resolution than delivery.
* Source clip audio is muted. Use a complete mix for **sound**.
  **audioOffset** delays its start on the output timeline, quantized to
  48 kHz samples. The end is trimmed or padded. Align an audible transient
  by subtracting its time in the mix from the time of contact on screen.
  Check the stereo image if you reverse a shot. Review the encoded mix by
  ear. A decoded sample count cannot establish the artistic sync.
* Keep the source files and recipe for further edits. The new motion.mp4
  is H.264 with optional AAC. Consult cut.log on failure. An interrupted
  encode may leave a partial file without a verified handoff. Use a new
  output folder. Compare frames around each cut and the impact, then
  review the whole piece at delivery size. This path streams RGB frames
  through at most two source readers and a single encoder. It is intended
  for SDR review, without HDR or alpha preservation.
