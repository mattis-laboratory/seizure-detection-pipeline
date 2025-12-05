# batches.py
"""
Hardcoded batch metadata:
- ITEMS: list of (date_str, edf_filename)
- DATE_DICT: EDF filename → measurement datetime (UTC)
"""

from datetime import datetime, timezone

# (UI / logging convenience) list of (date label, EDF filename)
ITEMS = [
    ("5/9/2025",  "xiaogang~ zhan_02520025-e690-46cb-a73c-8bfad7d93203.EDF"),
    ("5/10/2025", "xiaogang~ zhan_58b1b97e-0f8c-4b5d-bfba-fac0c42a0735.EDF"),
    ("5/11/2025", "xiaogang~ zhan_15e0da1a-f7ca-4555-9493-43aaefe43635.EDF"),
    ("5/12/2025", "xiaogang~ zhan_32b9a988-8e21-440a-a93f-60da126d9484.EDF"),
    ("5/13/2025", "xiaogang~ zhan_f60d5400-4f2e-47be-b3f4-7eb667cb2bd8 (1).EDF"),
    ("5/14/2025", "xiaogang~ zhan_5b7d5ec6-3284-48bf-b680-8786ce8b1060 (1).EDF"),

    ("9/3/2025",  "p35~ p60induce_ab30705f-6fd1-43c9-9c8b-e7845c325b39.EDF"),
    ("9/4/2025",  "p35~ p60induce_23ac7e5f-837e-4b75-b6a9-9bbf497c263d.EDF"),
    ("9/5/2025",  "p35~ p60induce_78143b16-2a60-4524-9a4f-57bf0acdbd73.EDF"),
    ("9/6/2025",  "p35~ p60induce_284ffe4f-3c88-40be-a3ab-0e03accaf127.EDF"),
    ("9/7/2025",  "p35~ p60induce_0003c5e0-8057-4fbc-8da2-fe18d4649458.EDF"),
    ("9/8/2025",  "p35~ p60induce_8f7c70af-dc9c-43f0-8206-004d1979408a.EDF"),
]

# EDF file -> measurement start time (UTC)
DATE_DICT = {
    "xiaogang~ zhan_02520025-e690-46cb-a73c-8bfad7d93203.EDF": datetime(2025, 5, 9, 9, 1, 54, tzinfo=timezone.utc),
    "xiaogang~ zhan_58b1b97e-0f8c-4b5d-bfba-fac0c42a0735.EDF": datetime(2025, 5, 10, 7, 0, 12, tzinfo=timezone.utc),
    "xiaogang~ zhan_15e0da1a-f7ca-4555-9493-43aaefe43635.EDF": datetime(2025, 5, 11, 7, 0, 12, tzinfo=timezone.utc),
    "xiaogang~ zhan_32b9a988-8e21-440a-a93f-60da126d9484.EDF": datetime(2025, 5, 12, 7, 0, 12, tzinfo=timezone.utc),
    "xiaogang~ zhan_f60d5400-4f2e-47be-b3f4-7eb667cb2bd8 (1).EDF": datetime(2025, 5, 13, 7, 0, 12, tzinfo=timezone.utc),
    "xiaogang~ zhan_5b7d5ec6-3284-48bf-b680-8786ce8b1060 (1).EDF": datetime(2025, 5, 14, 7, 0, 13, tzinfo=timezone.utc),

    "p35~ p60induce_ab30705f-6fd1-43c9-9c8b-e7845c325b39.EDF": datetime(2025, 9, 3, 7, 0, 10, tzinfo=timezone.utc),
    "p35~ p60induce_23ac7e5f-837e-4b75-b6a9-9bbf497c263d.EDF": datetime(2025, 9, 4, 7, 0, 10, tzinfo=timezone.utc),
    "p35~ p60induce_78143b16-2a60-4524-9a4f-57bf0acdbd73.EDF": datetime(2025, 9, 5, 7, 0, 11, tzinfo=timezone.utc),
    "p35~ p60induce_284ffe4f-3c88-40be-a3ab-0e03accaf127.EDF": datetime(2025, 9, 6, 7, 0, 11, tzinfo=timezone.utc),
    "p35~ p60induce_0003c5e0-8057-4fbc-8da2-fe18d4649458.EDF": datetime(2025, 9, 7, 7, 0, 10, tzinfo=timezone.utc),
    "p35~ p60induce_8f7c70af-dc9c-43f0-8206-004d1979408a.EDF": datetime(2025, 9, 8, 7, 0, 10, tzinfo=timezone.utc),
}
