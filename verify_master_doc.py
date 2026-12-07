"""Verify the master documentation is complete."""
from docx import Document
from pathlib import Path

doc_path = Path("docs/TerraMind_Master_Project_Documentation.docx")

if not doc_path.exists():
    print(f"ERROR: {doc_path} not found!")
    exit(1)

doc = Document(str(doc_path))

print("=" * 70)
print("TerraMind Master Documentation - Verification Report")
print("=" * 70)
print(f"\nFile: {doc_path}")
print(f"File size: {doc_path.stat().st_size:,} bytes")
print(f"Paragraphs: {len(doc.paragraphs)}")
print(f"Tables: {len(doc.tables)}")
print(f"Sections: {len(doc.sections)}")

# Extract all headings
headings = [(p.style.name, p.text) for p in doc.paragraphs if p.style.name.startswith('Heading')]

print(f"\nTotal headings found: {len(headings)}")
print("\n" + "=" * 70)
print("DOCUMENT STRUCTURE")
print("=" * 70)

# Group by heading level
level1_headings = [h[1] for h in headings if h[0] == 'Heading 1']

print(f"\nLevel 1 Headings ({len(level1_headings)}):")
for idx, heading in enumerate(level1_headings, 1):
    print(f"  {idx}. {heading}")

# Check for required sections
required_sections = [
    "1. Project Overview",
    "2. Study Area and Satellite Data",
    "3. End-to-End Processing Pipeline",
    "4. Land Cover Classification and Change Detection",
    "5. Software Architecture",
    "6. Repository Structure",
    "7. Application Features",
    "8. Alert Lifecycle",
    "9. Results and Outputs",
    "10. Setup",
    "11. Testing",
    "12. Glossary"
]

print("\n" + "=" * 70)
print("SECTION VERIFICATION")
print("=" * 70)

all_sections_present = True
for section in required_sections:
    found = any(section in h for h in level1_headings)
    status = "✓" if found else "✗"
    print(f"{status} {section}")
    if not found:
        all_sections_present = False

print("\n" + "=" * 70)
if all_sections_present:
    print("SUCCESS: All 12 required sections are present!")
else:
    print("WARNING: Some sections may be missing or have different titles")
print("=" * 70)

print("\nDocument can be opened in Microsoft Word to:")
print("1. Generate automatic Table of Contents")
print("2. Apply page numbers")
print("3. Review formatting and content")
print("4. Export as PDF if needed")
