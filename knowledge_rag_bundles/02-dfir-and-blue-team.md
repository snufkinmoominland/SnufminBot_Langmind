# RAG Bundle: 02-dfir-and-blue-team

> รวมเอกสารหมวดเดียวกันแบบ Self-Contained พร้อม Metadata สำหรับ LangMind RAG

---
[บริบทเอกสาร | หมวด: dfir-and-blue-team | ไฟล์: 02-dfir-and-blue-team/network-log-triage.md | Tags: c2-beaconing, cca-2560, dfir, log-analysis, lolbins, mitre-attack, network-triage | โยงถึง: ransomware-dfir-playbook, cca-2560-overview]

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

---
[บริบทเอกสาร | หมวด: dfir-and-blue-team | ไฟล์: 02-dfir-and-blue-team/ransomware-dfir-playbook.md | Tags: containment, csa-2562, dfir, incident-response, memory-dump, pdpa, ransomware | โยงถึง: network-log-triage, csa-2562-overview, pdpa-2562-breach-checklist, cca-2560-overview]

# Ransomware Incident Response Playbook (Dot-to-Dot)

แนวทางรับมือเหตุ Ransomware อย่างเป็นระบบ ลดโอกาสทำลายหลักฐานทางดิจิทัลโดยไม่ตั้งใจ

## 1. Ransomware Containment — หยุดการแพร่กระจายโดยไม่ทำลายหลักฐาน
- **แยกเครื่องออกจากเครือข่าย (Network Isolation):** ถอดสาย LAN / ปิด Wi-Fi หรือใช้คำสั่ง Isolate ผ่าน EDR/Firewall — **ห้ามรีสตาร์ตหรือปิดเครื่องทันที (Do NOT Power Off)** หากยังไม่ได้เก็บ Memory Dump เพราะข้อมูลใน RAM (เช่น Process ของมัลแวร์, กุญแจชั่วคราว, Network Socket) จะหายไปทั้งหมด
- **ปิดการใช้งานบัญชีต้องสงสัย:** ระงับ Account / Service Account / Token ที่ถูกใช้รันคำสั่งผิดปกติ และตรวจสอบ Domain Controller (AD) ว่ามีการสร้างบัญชีแฝงหรือไม่
- **ป้องกัน Lateral Movement:** ปิดพอร์ตที่ไม่จำเป็นชั่วคราว เช่น SMB (`445`), RDP (`3389`), WinRM (`5985`/`5986`) ระหว่าง Subnet

## 2. Ransomware Evidence Collection — เก็บหลักฐานทางดิจิทัล (DFIR)
- **Volatile Data (เก็บก่อน):** Memory Dump (`RAM`), รายการ Process ที่กำลังรัน, Active Network Connections, Logged-on Users
- **Disk & Logs:**
  - ทำ Forensic Image หรือ Snapshot ของเครื่อง/VM ต้นเหตุ
  - รวบรวม Windows Event Logs (`Security.evtx`, `System.evtx`, `Microsoft-Windows-PowerShell/Operational.evtx`, `Sysmon`)
  - เก็บ Ransom Note (ไฟล์เรียกค่าไถ่) และ Hash (`SHA-256`) ของไฟล์ Binary ต้องสงสัยเพื่อตรวจสอบกับฐานข้อมูล Threat Intel / No More Ransom
  - เก็บ Firewall / VPN / Proxy Logs เพื่อหา **Initial Access Vector** (เข้าทางไหน เช่น ช่องโหว่ VPN, Phishing, รหัสผ่าน RDP รั่ว)

## 3. Ransomware Eradication & Recovery — กำจัดและกู้คืนอย่างปลอดภัย
- ตรวจสอบจุดฝังตัวถาวร (Persistence) เช่น Scheduled Tasks, Services, Registry Run Keys, WMI Subscriptions
- อุดช่องโหว่ต้นเหตุ (Patch / เปลี่ยนรหัสผ่านทั้งหมด / เปิด MFA) ก่อนนำเครื่องกลับเข้าเครือข่าย
- กู้คืนข้อมูลจาก **Offline / Immutable Backup** ที่ผ่านการสแกนแล้วว่าไม่ติดมัลแวร์

## 4. Ransomware Legal & Reporting — การแจ้งเหตุตามกฎหมายไทย
- ประเมินระดับผลกระทบตาม **พ.ร.บ.ไซเบอร์ (CSA)** → ดู [พ.ร.บ. ไซเบอร์ (CSA 2562)](../01-thai-cyber-law/csa-2562-overview.md)
- ประเมินว่ามีการขโมยข้อมูลส่วนบุคคล (Double Extortion / Data Exfiltration) หรือไม่ — หากมี ต้องแจ้ง **สคส. (PDPC) ภายใน 72 ชั่วโมง** → ดู [PDPA & Breach Checklist](../01-thai-cyber-law/pdpa-2562-breach-checklist.md)
- เทียบพฤติกรรมการตรวจจับ Log เพิ่มเติม → ดู [แนวทางตรวจสอบ Log & Network Triage](network-log-triage.md)
