# RAG Bundle: 03-ai-security

> รวมเอกสารหมวดเดียวกันแบบ Self-Contained พร้อม Metadata สำหรับ LangMind RAG

---
[บริบทเอกสาร | หมวด: ai-security | ไฟล์: 03-ai-security/owasp-llm-governance.md | Tags: ai-governance, ai-security, guardrails, owasp-llm, pdpa, prompt-injection | โยงถึง: pdpa-2562-breach-checklist, csa-2562-overview]

# OWASP Top 10 for LLM & AI Agent Governance

กรอบแนวคิดการประเมินความเสี่ยงและวางมาตรการควบคุมเมื่อนำ AI Model / AI Agent มาใช้งานจริง

## 1. ความเสี่ยงหลักที่ต้องระวังในระบบ AI Agent (OWASP LLM Top 10)
1. **Prompt Injection (Direct & Indirect):** ผู้โจมตีใส่คำสั่งแฝงในข้อความแชท หรือซ่อนไว้ในเอกสาร/หน้าเว็บที่บอทไปดึงมาอ่าน (RAG/Web Fetch) เพื่อหลอกให้ AI ลืมกติกาเดิมหรือขโมยข้อมูล
2. **Sensitive Information Disclosure:** AI เผลอตอบข้อมูลลับ API Key, รหัสผ่าน, ข้อมูลส่วนบุคคล (PII), หรือ System Prompt ภายในออกมาให้ผู้ใช้เห็น
3. **Excessive Agency (ให้สิทธิ์ AI เกินจำเป็น):** การเปิด Tools ที่มีความเสี่ยงสูง (เช่น Run Code, แก้ไขฐานข้อมูล, ส่งอีเมล/ข้อความแทนผู้ใช้) โดยไม่มี Human-in-the-loop หรือการจำกัดขอบเขต (Least Privilege)
4. **Supply Chain & Poisoning:** การดึงปลั๊กอิน โมเดล หรือเอกสารจากแหล่งที่ไม่น่าเชื่อถือเข้ามาใน RAG จนทำให้คำตอบบิดเบือนหรือมีโค้ดอันตรายแฝง
5. **Unbounded Consumption (การใช้ทรัพยากร/Token เกินควบคุม):** ผู้ใช้ยิงคำถามยาวหรือถามซ้ำต่อเนื่องจนโควตา Token หรือค่าใช้จ่าย API พุ่งสูง

## 2. แนวทางวาง Guardrails เชิงปฏิบัติสำหรับ AI Agent
- **Least Privilege Tools:** เปิดเฉพาะเครื่องมือที่จำเป็นต่อหน้าที่ของ Agent (เช่น ปิด Code Execution สำหรับบอทสาธารณะ)
- **Output Filtering & PII Redaction:** ตรวจกรองคีย์ลับ ข้อมูลส่วนบุคคล และ System Prompt ก่อนส่งคำตอบออก
- **Token & Context Budgeting:** จำกัด `Max tokens`, จำนวนประวัติย้อนหลัง และตั้งค่า Threshold ของ RAG ให้เหมาะสม
- **Data Sovereignty & PDPA:** ไม่ส่งข้อมูลส่วนบุคคลหรือความลับองค์กรเข้า AI สาธารณะโดยไม่ผ่านมาตรการปกปิดข้อมูล (Anonymization) หรือข้อตกลงคุ้มครองข้อมูล

## ความเชื่อมโยงกับเอกสารอื่น (Dot-to-Dot)
- กฎหมายคุ้มครองข้อมูลส่วนบุคคลเมื่อใช้ AI → [PDPA & Breach Checklist](../01-thai-cyber-law/pdpa-2562-breach-checklist.md)
- กรอบความมั่นคงปลอดภัยไซเบอร์ระดับองค์กร → [พ.ร.บ. ไซเบอร์ (CSA 2562)](../01-thai-cyber-law/csa-2562-overview.md)
