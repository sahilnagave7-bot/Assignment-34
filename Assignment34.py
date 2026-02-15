import os
import sys
import time
import shutil
import schedule
import hashlib
import smtplib
from email.message import EmailMessage
from datetime import datetime


DEFAULT_EXCLUDE = [".tmp", ".log", ".exe"]
HISTORY_FILE = "BackupHistory.txt"

def CreateLog():
    os.makedirs("Logs", exist_ok=True)
    return "Logs/BackupLog_%s.log" % datetime.now().strftime("%Y%m%d_%H%M%S")

def WriteLog(LogFile, Msg):
    try:
        f = open(LogFile,"a")
        f.write("%s : %s\n" % (time.ctime(), Msg))
        f.close()
    except:
        pass

def CalculateHash(Path):
    hobj = hashlib.md5()
    try:
        f = open(Path,"rb")
        while True:
            data = f.read(1024)
            if not data:
                break
            hobj.update(data)
        f.close()
        return hobj.hexdigest()
    except:
        return None

def IsExcluded(FileName, UserExclude):
    ext = os.path.splitext(FileName)[1]
    return ext in DEFAULT_EXCLUDE or ext in UserExclude

def Backup(Source, Destination, LogFile, UserExclude=[]):
    CopiedFiles = []
    os.makedirs(Destination, exist_ok=True)

    for root, dirs, files in os.walk(Source):
        for file in files:
            if IsExcluded(file, UserExclude):
                WriteLog(LogFile, "Excluded : " + file)
                continue

            src = os.path.join(root,file)
            rel = os.path.relpath(src,Source)
            dst = os.path.join(Destination,rel)

            os.makedirs(os.path.dirname(dst), exist_ok=True)

            if not os.path.exists(dst) or CalculateHash(src)!=CalculateHash(dst):
                shutil.copy2(src,dst)
                CopiedFiles.append(rel)
                WriteLog(LogFile,"Copied : "+rel)

    return CopiedFiles

def CreateZip(Folder, LogFile):
    ZipName = "Backup_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.make_archive(ZipName,"zip",Folder)
    WriteLog(LogFile,"Zip Created : "+ZipName+".zip")
    return ZipName + ".zip"

def SendMail(LogFile, ZipName):
    try:
        sender = "@gmail.com"   
        password = "Password"         
        receiver = "@gmail.com"   

        msg = EmailMessage()
        msg["Subject"] = "Backup Completed"
        msg["From"] = sender
        msg["To"] = receiver
        msg.set_content("Backup completed successfully.\nZip File : " + ZipName)

        f = open(LogFile,"rb")
        msg.add_attachment(f.read(), maintype="text", subtype="plain", filename=LogFile)
        f.close()

        server = smtplib.SMTP_SSL("smtp.gmail.com",465)
        server.login(sender,password)
        server.send_message(msg)
        server.quit()

        WriteLog(LogFile,"Email Sent Successfully")

    except Exception as e:
        WriteLog(LogFile,"Mail Error : "+str(e))

# ================= BACKUP HISTORY =================
def AddHistory(FileCount, ZipName):
    size = os.path.getsize(ZipName)
    f = open(HISTORY_FILE,"a")
    f.write("%s | Files:%d | Zip:%s | Size:%d bytes\n"
            % (time.ctime(), FileCount, ZipName, size))
    f.close()

def ShowHistory():
    if not os.path.exists(HISTORY_FILE):
        print("No history found")
        return
    f = open(HISTORY_FILE)
    print(f.read())
    f.close()

# ================= RESTORE FEATURE =================
def RestoreBackup(ZipFile, Destination):
    try:
        os.makedirs(Destination, exist_ok=True)
        shutil.unpack_archive(ZipFile,Destination)
        print("Restore completed successfully")
    except Exception as e:
        print("Restore Error:",e)

# ================= MAIN BACKUP PROCESS =================
def StartBackup(Source):
    LogFile = CreateLog()
    WriteLog(LogFile,"Backup Started")

    files = Backup(Source,"BackupData",LogFile)

    ZipName = CreateZip("BackupData",LogFile)

    AddHistory(len(files),ZipName)

    SendMail(LogFile,ZipName)

    WriteLog(LogFile,"Backup Completed")

# ================= MAIN FUNCTION =================
def main():

    # Restore command
    if len(sys.argv)==4 and sys.argv[1]=="-restore":
        RestoreBackup(sys.argv[2],sys.argv[3])
        return

    # History command
    if len(sys.argv)==2 and sys.argv[1]=="-history":
        ShowHistory()
        return

    # Scheduler Backup
    if len(sys.argv)==3:
        interval = int(sys.argv[1])
        source = sys.argv[2]

        schedule.every(interval).minutes.do(StartBackup,source)

        print("Backup scheduler started...")
        print("Press CTRL + C to stop")

        while True:
            schedule.run_pending()
            time.sleep(1)

    else:
        print("Usage:")
        print("Backup  : python MarvellousDataShield.py 5 Data")
        print("Restore : python MarvellousDataShield.py -restore file.zip Folder")
        print("History : python MarvellousDataShield.py -history")

if __name__=="__main__":
    main()
