import os
import paramiko
from dotenv import load_dotenv

load_dotenv()
hote = os.getenv("VM_HOTE")
utilisateur = os.getenv("VM_UTILISATEUR")
mot_de_passe = os.getenv("VM_MOT_DE_PASSE")

client = paramiko.SSHClient()
client.load_system_host_keys()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    client.connect(hote, username=utilisateur, password=mot_de_passe, timeout=10)
    _, sortie, _ = client.exec_command("systemctl is-active nginx")
    print("nginx :", sortie.read().decode().strip())
finally:
    client.close()