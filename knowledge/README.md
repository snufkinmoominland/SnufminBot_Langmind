# Moomin SEC Knowledge Base (MM-OS v2.0)

คลังองค์ความรู้หลักของ **Moomin SEC (`Snufkin.moominland`)** ออกแบบมาเพื่อใช้งานร่วมกัน 2 ทาง:
1. **GitBook Documentation** — คู่มือออนไลน์สำหรับผู้เรียนและผู้ติดตามสาย Cybersecurity, DFIR, AI และกฎหมายไซเบอร์ไทย
2. **LangMind RAG Knowledge Base** — เอกสาร Markdown โครงสร้างสะอาดสำหรับอัปโหลดเข้าคลังความรู้ใน LangMind เพื่อช่วยให้บอทตอบคำถามได้แม่นยำและประหยัด Token

## หลักการสะสมความรู้ (Dot-to-Dot Curation)
- **Atomic Notes:** แยก 1 หัวข้อต่อ 1 ไฟล์ เพื่อให้ระบบ RAG ค้นพบเฉพาะส่วนที่ตรงคำถามจริง ๆ
- **Structured Headings:** ใช้หัวข้อ `#`, `##`, `###` และตารางชัดเจน
- **Weekly Curation:** คัดเฉพาะข่าวหรือช่องโหว่สำคัญจาก Channel `@SnufminRobot` มาสรุปเก็บรายสัปดาห์ในโฟลเดอร์ `04-weekly-threat-intel/` แทนการโยนข่าวดิบทุกวันเข้า RAG
