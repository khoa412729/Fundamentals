const catalogV3=()=>({
  "version": "3.0.0",
  "repo": "khoa412729/Fundamentals",
  "baseline": "e1669927627ac52e111212088e917c0553461688",
  "routes": [
    {
      "domain": "education",
      "id": "review-lesson",
      "path": "agent-harness/unified/workspaces/education/causal-reasoning.md",
      "blob": "cc27bdb468f1feec0c68c278c5957dab18dc8f49",
      "aliases": [
        "review lesson",
        "review education",
        "rà soát học liệu",
        "kiểm tra bài học"
      ],
      "purpose": "Lesson structure and answer-key inventory",
      "repo": "khoa412729/Fundamentals",
      "ref": "e1669927627ac52e111212088e917c0553461688",
      "mode": "read",
      "adapter": "github",
      "skill": "source-review"
    },
    {
      "domain": "administration",
      "id": "review-execution-qa",
      "path": "portable-ai-context/04_methodologies/06_EXECUTION_QA.md",
      "blob": "d8d9e17828975e3346de64be70dea4d992170f51",
      "aliases": [
        "review administrative qa",
        "review administration",
        "rà soát quy trình hành chính"
      ],
      "purpose": "Internal administrative QA process inventory",
      "repo": "khoa412729/Fundamentals",
      "ref": "e1669927627ac52e111212088e917c0553461688",
      "mode": "read",
      "adapter": "github",
      "skill": "source-review"
    },
    {
      "domain": "knowledge",
      "id": "review-methodologies",
      "path": "portable-ai-context/04_methodologies/README.md",
      "blob": "0688b1ac27a43ae280c0cab9df3efc37816e5f31",
      "aliases": [
        "review knowledge index",
        "review knowledge",
        "rà soát kho tri thức"
      ],
      "purpose": "Methodology index inventory",
      "repo": "khoa412729/Fundamentals",
      "ref": "e1669927627ac52e111212088e917c0553461688",
      "mode": "read",
      "adapter": "github",
      "skill": "source-review"
    },
    {
      "domain": "engineering",
      "id": "audit-release",
      "path": "agent-harness/autonomous/acceptance-v2.3.0.json",
      "blob": "00395033ca68262c55d5fc4543bcb73afc59cd4d",
      "aliases": [
        "audit release",
        "review engineering",
        "kiểm toán phiên bản"
      ],
      "purpose": "Accepted baseline release evidence",
      "repo": "khoa412729/Fundamentals",
      "ref": "e1669927627ac52e111212088e917c0553461688",
      "mode": "read",
      "adapter": "github",
      "skill": "source-review"
    },
    {
      "domain": "operations",
      "id": "review-acc-guide",
      "path": "automation/README.md",
      "blob": "65b097ad7fb13d7901783a9ffe78f8e776040ff1",
      "aliases": [
        "review operations guide",
        "review personal operations",
        "rà soát vận hành cá nhân"
      ],
      "purpose": "ACC operating guide inventory",
      "repo": "khoa412729/Fundamentals",
      "ref": "e1669927627ac52e111212088e917c0553461688",
      "mode": "read",
      "adapter": "github",
      "skill": "source-review"
    }
  ]
});
export {catalogV3};

// Companion pins for the immutable v3 catalog. Keep the serialized catalog and
// ledger compatible. Verify changes from the exact Git blob bytes and the
// canonical output in evidence/domain-receipt.json, independently of adapters.
const documentPins = {
  cc27bdb468f1feec0c68c278c5957dab18dc8f49: {
    bytes: 1535,
    content: "0cd53d4635aee5989abf6cd5539f914e99d1e1a1c8db31e9dc318258bf3fd948",
    output: "b783ec390239b0bc50d9fe504c243d91672c68560d3a8cb29b68b6ae803bd8bc",
  },
  d8d9e17828975e3346de64be70dea4d992170f51: {
    bytes: 5356,
    content: "1b62f376b9e808662bef82dda53f65cdc9c214fd6f91529ffacec164fb399cd4",
    output: "e441b80846aad5f1664ed040c7fd49e4ef009e086bbc9fe30fc114c3c26e2462",
  },
  "0688b1ac27a43ae280c0cab9df3efc37816e5f31": {
    bytes: 2749,
    content: "8ddd2f6910495250eb890c66c0084cff48f1836260588666f94eb4811991fbef",
    output: "c04945dae740b351d641c9d4389ddec42f99cbe23220b89ac7e0115eb21d5483",
  },
  "00395033ca68262c55d5fc4543bcb73afc59cd4d": {
    bytes: 4806,
    content: "eb344a6b475cfec1bfe555bd331271aa3b6c520a7661f3fde26062173863c903",
    output: "a961d3de3e27aa88f7c4518f9147afd32f152567c9e9385b69f30e9b5f2e0b84",
  },
  "65b097ad7fb13d7901783a9ffe78f8e776040ff1": {
    bytes: 14361,
    content: "1284edae59c4b3bf3baafda2e1e55736250525e46f13896c20ab65b2970b7abd",
    output: "4a0e81929090acbcc6207e8625a651c020347f44fef54924fdf9073bae9857d0",
  },
};
export function documentPin(blob) {
  if(!Object.hasOwn(documentPins,blob))throw Error("unreviewed document blob");
  return {...documentPins[blob]};
}
