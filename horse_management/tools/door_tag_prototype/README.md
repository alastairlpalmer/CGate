# Door tag prototype

A test of the door tag design in `docs/DOOR_TAGS_PLAN.md`. Not part of the
app. The build moves `silks.py` and `tag_pdf.py` into the app (plan,
section 8) and deletes this folder.

- `silks.py`: racing colours as fields, the colour words, and one drawing
  with two renderers (SVG for the screen, ReportLab for the PDF).
- `tag_pdf.py`: the tag layout. One tag on each page, or tags on A4 with
  cut lines.
- `make_samples.py`: makes sample PDFs and a sheet of every design. The
  horses and owners are invented.

```bash
cd horse_management/tools/door_tag_prototype
pip install "reportlab~=5.1.3" "qrcode~=8.2"
python make_samples.py /tmp/door-tags
```
