# Moomin SEC Knowledge Base (MM-OS v2.0)

คลังองค์ความรู้หลักของ **Moomin SEC (`Snufkin.moominland`)** ออกแบบตามแนวคิด **Lightweight GraphRAG + Self-Contained Chunking** เพื่อใช้งานร่วมกัน 2 ทาง:
1. **GitBook / Obsidian** — เขียนและจัดระเบียบโน้ตเป็นระบบด้วย `tags` และ `[[Wikilink]]`
2. **LangMind RAG** — ระบบสคริปต์อัตโนมัติ ([build_rag_map.py](build_rag_map.py)) จะสแกนโน้ตทั้งหมดแล้วสร้าง:
   - [แผนที่ความเชื่อมโยงกลาง (Dot-to-Dot Map)](00-dot-to-dot-map.md) อัตโนมัติเมื่อ `git push`
   - ไฟล์รวมหมวดสะอาด ๆ ใน `../knowledge_rag_bundles/` พร้อมอัปโหลดเข้า **คลังความรู้ LangMind**

## เทมเพลตสำหรับโน้ตใหม่ใน Obsidian (คัดลอกไปใช้ได้ทันที)
```yaml
---
category: dfir-and-blue-team
tags: [ransomware, dfir, pdpa]
related:
  - "[[csa-2562-overview]]"
---
```
- **ทริกสำคัญ:** ตั้งชื่อหัวข้อย่อย `##` ให้มีบริบทติดหัวข้อเสมอ (เช่น `## 2. Ransomware Evidence Collection`) เพื่อเวลา LangMind RAG ตัดแบ่งท่อนข้อความ คำตอบจะไม่หลุดบริบทครับ
