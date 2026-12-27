---
category: dfir-and-blue-team
tags: [dfir, log-analysis, network-triage, lolbins, c2-beaconing, mitre-attack, cca-2560]
related:
  - "[[ransomware-dfir-playbook]]"
  - "[[cca-2560-overview]]"
---

# แนวทางตรวจสอบ Log & Network Triage เบื้องต้น

หลักการเชื่อมโยงจุดข้อมูล (Dot-to-Dot) เมื่อพบพฤติกรรมต้องสงสัยในระบบและเครือข่าย

## 1. Host Triage — การอ่าน Memory & Process Behavior
- **Parent-Child Process ผิดปกติ:** เช่น `winword.exe` หรือ `excel.exe` ไปเปิด `powershell.exe`, `cmd.exe`, `wscript.exe`, หรือ `mshta.exe`
- **Living off the Land (LOLBins):** ตรวจสอบการใช้เครื่องมือมาตรฐานของระบบในทางที่ผิด เช่น `certutil.exe`, `bitsadmin.exe`, `rundll32.exe`, `regsvr32.exe`, `curl.exe`
- **การรันจากตำแหน่งแปลกปลอม:** Executable ที่รันจาก `C:\Users\Public\`, `%TEMP%`, `%APPDATA%` หรือ `/tmp`, `/dev/shm` บน Linux

## 2. Network Triage — การตรวจสอบ Firewall & DNS Logs
- **Beaconing Pattern:** การติดต่อไปยัง IP/Domain ภายนอกซ้ำ ๆ เป็นจังหวะสม่ำเสมอ (Command & Control / C2)
- **DNS Anomaly:** DNS Query ยาวผิดปกติ หรือส่งถี่ผิดปกติไปยังโดเมนแปลกใหม่ (DNS Tunneling / DGA)
- **Data Exfiltration:** ปริมาณ Outbound Traffic สูงผิดปกติออกนอกองค์กรในช่วงนอกเวลาทำงาน ไปยัง Cloud Storage หรือ IP ต่างประเทศที่ไม่รู้จัก

## 3. เช็กลิสต์เตรียมข้อมูลก่อนเขียน Detection Rule (Sigma / KQL)
1. **Timestamp (พร้อม Timezone)** ของเหตุการณ์ (สอดคล้องกับการเก็บ Log อย่างน้อย 90 วันตาม [พ.ร.บ. คอมพิวเตอร์ (CCA)](../01-thai-cyber-law/cca-2560-overview.md))
2. **Source IP / Destination IP / Port / Domain**
3. **Process Name + Command-Line Arguments** ที่พบใน Log
4. **ผลลัพธ์เบื้องต้น** (ถูก Block หรือ Allow) เพื่อเทียบเคียงกับ **MITRE ATT&CK** และเขียน **Sigma / KQL Rule** ต่อได้ทันที

## ความเชื่อมโยงกับเอกสารอื่น (Dot-to-Dot)
- ขั้นตอนรับมือเมื่อพบ Ransomware จริง → [Ransomware Incident Response Playbook](ransomware-dfir-playbook.md)
- หลักการจัดเก็บ Log ตามกฎหมายไทย → [พ.ร.บ. คอมพิวเตอร์ (CCA)](../01-thai-cyber-law/cca-2560-overview.md)
