"""Static package signals. No document activation, extraction or relationship traversal."""
from collections import Counter
import io
import stat
import struct
import unicodedata
from xml.parsers import expat
import zipfile
import zlib


MAIN = {
    ".docx": ("word/document.xml", "document", "wordprocessingml.document.main+xml"),
    ".xlsx": ("xl/workbook.xml", "workbook", "spreadsheetml.sheet.main+xml"),
}
DOCUMENT_RELATIONS = {
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
    "http://purl.oclc.org/ooxml/officeDocument/relationships/officeDocument",
}
PARTS = {
    "comments": ("word/comments", "xl/comments", "xl/threadedcomments/"),
    "embedded": ("word/embeddings/", "xl/embeddings/"),
    "external_links": ("xl/externallinks/", "xl/connections.xml"),
    "revision_history": ("xl/revisions/", "word/people.xml", "xl/persons/"),
    "custom_metadata": ("docprops/custom.xml", "customxml/"),
    "media": ("xl/media/", "word/media/"),
    "active_content": ("xl/activex/", "word/activex/", "xl/vba", "word/vba", "xl/macrosheets/"),
}


def reject(*args):
    raise ValueError("unsupported package")


def inspect_xml(stream, part, expected, counts, markers):
    # Expat does not build a tree. Reject declarations before entity expansion.
    parser = expat.ParserCreate(namespace_separator="|")
    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    parser.SkippedEntityHandler = reject
    root = None
    property_name = None
    main_path, root_type, content_type = expected

    relationships = part.lower().endswith(".rels")
    core = part.lower() == "docprops/core.xml"
    word = part.lower().startswith("word/")
    worksheet = part.lower().startswith("xl/worksheets/")

    def start(tag, attributes):
        nonlocal root, property_name
        local = tag.rsplit("|", 1)[-1]
        if root is None:
            root = local
            if part == main_path and root == root_type and tag in (
                    "http://schemas.openxmlformats.org/" + content_type.split(".")[0] + "/2006/main|" + root_type,
                    "http://purl.oclc.org/ooxml/" + content_type.split(".")[0] + "/main|" + root_type):
                markers.add("main")
        if part == "[Content_Types].xml" and local == "Override" and attributes.get("PartName") == "/" + main_path:
            if (root != "Types" or "type" in markers or
                    attributes.get("ContentType") != "application/vnd.openxmlformats-officedocument." + content_type):
                reject()
            markers.add("type")
        if relationships and local == "Relationship":
            relation = attributes.get("Type", "")
            if relation.endswith(("/oleObject", "/package", "/attachedTemplate", "/vbaProject")):
                counts["embedded_or_active_relationships"] += 1
            if attributes.get("TargetMode", "").lower() == "external":
                counts["external_relationships"] += 1
            elif part == "_rels/.rels" and relation in DOCUMENT_RELATIONS:
                if root != "Relationships" or "target" in markers or attributes.get("Target") not in (main_path, "/" + main_path):
                    reject()
                markers.add("target")
        if core and local in ("creator", "lastModifiedBy", "revision"):
            property_name = "revision_metadata" if local == "revision" else "author_metadata"
        if part == "xl/workbook.xml" and local == "sheet" and attributes.get("state") in ("hidden", "veryHidden"):
            counts["hidden_sheets"] += 1
        if worksheet and local in ("row", "col") and attributes.get("hidden") in ("1", "true"):
            counts["hidden_rows_or_column_ranges"] += 1
        if word:
            if local in ("ins", "del", "moveFrom", "moveTo") or local.endswith("PrChange"):
                counts["revision_marks"] += 1
            elif local in ("vanish", "webHidden"):
                counts["hidden_text_marks"] += 1

    def text(value):
        nonlocal property_name
        if property_name and value.strip():
            counts[property_name] += 1
            property_name = None

    def end(tag):
        nonlocal property_name
        property_name = None

    parser.StartElementHandler = start
    if core:
        parser.CharacterDataHandler = text
        parser.EndElementHandler = end
    parser.ParseFile(stream)


def inspect(data, suffix, xml_budget=None):
    if suffix not in MAIN or not data.startswith(b"PK\x03\x04") or (xml_budget is not None and xml_budget <= 0):
        reject()
    counts = Counter()
    markers, names = set(), set()
    xml_bytes = 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            if package.comment:
                counts["archive_metadata"] += 1
            for item in package.infolist():
                name = item.filename
                normalized = unicodedata.normalize("NFC", name).casefold()
                if (name != item.orig_filename or normalized in names or item.flag_bits & 1 or
                        item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) or
                        stat.S_ISLNK(item.external_attr >> 16) or any(c in name for c in "\\:%") or
                        any(piece in ("", ".", "..") for piece in name.removesuffix("/").split("/"))):
                    reject()
                names.add(normalized)
                if item.is_dir():
                    continue
                if item.comment:
                    counts["archive_metadata"] += 1
                for category, prefixes in PARTS.items():
                    if normalized.startswith(prefixes):
                        counts[category + "_parts"] += 1
                if not normalized.endswith((".xml", ".rels")):
                    counts["opaque_parts"] += 1
                    continue
                xml_bytes += item.file_size
                if xml_budget is not None and xml_bytes > xml_budget:
                    reject()
                with package.open(item) as stream:
                    inspect_xml(stream, name, MAIN[suffix], counts, markers)
    except (expat.ExpatError, RuntimeError, EOFError, LookupError, zlib.error, struct.error, zipfile.BadZipFile):
        raise ValueError("unsupported package") from None
    if markers != {"main", "type", "target"}:
        reject()
    return dict(format=suffix[1:], signals=counts, xml_bytes=xml_bytes,
                content_screening="unverified", publication_authorized=False)
