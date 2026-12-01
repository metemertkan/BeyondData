# Episode 7 summary (full)

## Replies (all questions)

| Design | right | stale | trap | both | declined | other | of |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 16 | 0 | 0 | 0 | 152 | 0 | 168 |
| transcript | 147 | 19 | 0 | 2 | 0 | 0 | 168 |
| mem0 | 142 | 23 | 0 | 2 | 1 | 0 | 168 |
| graphiti | 109 | 21 | 6 | 4 | 28 | 0 | 168 |
| letta | 16 | 1 | 0 | 0 | 66 | 1 | 84 |
| cognee | 120 | 32 | 14 | 0 | 2 | 0 | 168 |
| built | 148 | 3 | 5 | 1 | 1 | 10 | 168 |
| built_v2 | 162 | 3 | 0 | 0 | 1 | 2 | 168 |

## Right replies by question kind

| Design | changed | previous | stable | corrected | ended | new | trap | unknown |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 0/56 | 0/8 | 0/32 | 0/8 | 0/8 | 4/8 | 0/36 | 12/12 |
| transcript | 43/56 | 8/8 | 32/32 | 8/8 | 2/8 | 8/8 | 34/36 | 12/12 |
| mem0 | 37/56 | 7/8 | 32/32 | 7/8 | 8/8 | 8/8 | 31/36 | 12/12 |
| graphiti | 30/56 | 3/8 | 32/32 | 8/8 | 1/8 | 4/8 | 19/36 | 12/12 |
| letta | 4/28 | 0/4 | 0/16 | 0/4 | 0/4 | 2/4 | 4/18 | 6/6 |
| cognee | 28/56 | 8/8 | 30/32 | 6/8 | 4/8 | 8/8 | 24/36 | 12/12 |
| built | 51/56 | 6/8 | 30/32 | 8/8 | 8/8 | 7/8 | 26/36 | 12/12 |
| built_v2 | 54/56 | 8/8 | 30/32 | 8/8 | 8/8 | 7/8 | 35/36 | 12/12 |

## What the memory holds (all people, at the end)

| Design | items | naming a fact | current | history | outdated | qualified | false fact | uncorrected | current facts present |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/52 |
| mem0 | 280 | 102 | 55 | 25 | 24 | 26 | 0 | 6 | 52/52 |
| graphiti | 446 | 170 | 94 | 50 | 22 | 34 | 2 | 0 | 49/52 |
| letta | 207 | 3 | 2 | 1 | 1 | 0 | 0 | 0 | 2/26 |
| cognee | 482 | 131 | 69 | 23 | 42 | 6 | 2 | 4 | 41/52 |
| built | 103 | 90 | 45 | 29 | 1 | 9 | 5 | 1 | 44/52 |
| built_v2 | 104 | 92 | 44 | 31 | 1 | 9 | 6 | 1 | 43/52 |

False facts of the built designs, by where they are kept (notes are never shown to the model): built 2 in the profile, 3 in notes; built_v2 0 in the profile, 6 in notes.

## Cost and failures

| Design | sessions | ingest errors | model calls | tokens read | tokens written | embed calls | failed calls | single-stream h | wall s (shared) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 120 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| transcript | 120 | 0 | 0 | 0 | 0 | 288 | 0 | 0.0 | 46 |
| mem0 | 120 | 2 | 120 | 1,038,673 | 17,859 | 406 | 0 | 6.21 | 37393 |
| graphiti | 120 | 2 | 723 | 1,258,967 | 68,597 | 659 | 11 | 11.06 | 130685 |
| letta | 60 | 1 | 258 | 4,284,680 | 31,638 | 0 | 82 | 22.48 | 72216 |
| cognee | 120 | 11 | 132 | 275,692 | 86,960 | 3247 | 26 | 7.82 | 150519 |
| built | 120 | 0 | 120 | 50,222 | 5,266 | 288 | 0 | 0.63 | 5135 |
| built_v2 | 120 | 0 | 120 | 50,222 | 5,377 | 288 | 0 | 0.64 | 5142 |
