"""Save the mail the desk sent to one invented member, with its PDF statement, from the local mail catcher.

The mail catcher publishes no port, so this runs in the tools container on the stack's internal network:

    docker compose run --rm tools python -I tools/fetch_mail.py alain.leblanc.34@members.example.test

Each message is saved as data/runtime/mail/<address>/<n>.eml and each PDF attachment beside it. The catcher
accepts any password; it holds only invented mail.
"""
import email
import imaplib
import os
import sys

addr = sys.argv[1] if len(sys.argv) == 2 else sys.exit("usage: fetch_mail.py <member's email address>")
out = os.path.join("data", "runtime", "mail", addr)
os.makedirs(out, exist_ok=True)
m = imaplib.IMAP4("mail", 3143)
m.login(addr, "local-test")
m.select("INBOX")
nums = m.search(None, "ALL")[1][0].split()
for n in nums:
    raw = m.fetch(n, "(RFC822)")[1][0][1]
    with open(os.path.join(out, f"{int(n)}.eml"), "wb") as f:
        f.write(raw)
    msg = email.message_from_bytes(raw)
    print(f"{int(n)}: {msg['Subject']}")
    for part in msg.walk():
        name = part.get_filename()
        if name and name.lower().endswith(".pdf"):
            with open(os.path.join(out, f"{int(n)}-{os.path.basename(name)}"), "wb") as f:
                f.write(part.get_payload(decode=True))
            print(f"   saved {os.path.join(out, f'{int(n)}-{os.path.basename(name)}')}")
print(f"{len(nums)} message(s) for {addr} in {out}")
m.logout()
