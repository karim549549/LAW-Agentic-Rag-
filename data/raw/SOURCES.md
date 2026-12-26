# Source documents

## labour-law-14-2025.pdf

- Document: Law 14 of 2025 promulgating the Labour Law, Official Gazette issue 18 (supplement), 3 May 2025, 112 pages
- Publisher: Egyptian Ministry of Labour
- URL: https://www.labour.gov.eg/media/0iedik3q/%D8%A7%D9%84%D9%82%D8%A7%D9%86%D9%88%D9%86-%D8%B1%D9%82%D9%85-14-%D9%84%D8%B3%D9%86%D8%A9-2025-%D8%A8%D8%A5%D8%B5%D8%AF%D8%A7%D8%B1-%D9%82%D8%A7%D9%86%D9%88%D9%86-%D8%A7%D9%84%D8%B9%D9%85%D9%84.pdf
- Retrieved: 2026-12-26
- SHA-256: 4e6dd6d27d1680dc36aa8767539aa24277306831f73eca3e0b0b08a4e96a62c0

Known extraction problem: plain text extraction reverses some numbers. Page 57 prints 85% and 75%, but extraction returns 58% and 57%.

`api/src/labour_law/pdf_text.py` corrects this by using character positions.
