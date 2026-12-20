"""Field patterns for the initial marksheet extraction prototype.

Keys match ground-truth label files in data/label/.
"""

FIELDS = {
    "student_name": r"Name\s*[:\-]?\s*(.+)",
    "roll_no": r"Roll\s*(?:No|Number)\.?\s*[:\-=]*?\s*(\w+)",
    "total_marks": r"Total(?:\s*Marks)?\s*[:\-]?\s*(\d+)",
    "result_status": r"Result(?:\s*Status)?\s*[:\-]?\s*(PASS|FAIL)",
}
