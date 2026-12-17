"""Recompute userExperienceService's AES key and decrypt its embedded server URLs (uses openssl CLI)."""
import base64, subprocess
s = "623a886c269d743e943d1b35b688587d"
t = (s[7:18] + s[24:32] + s[0:7] + s[18:24])[8:24]
key = t[0:4] + str(int(t[4:10]) - 386975) + t[10:16]
print("key:", key, len(key))
for c in ["i0wOacrSK3s7Ghfxi7qq/OlKjFcgbslSuP2rBEhjlas=",
          "SMm4owsZFcZwIGThwfCcApOKwnarjoFeaPGlpMeICjk=",
          "SMm4owsZFcZwIGThwfCcAolXsgawkqxyd0gpPkQMW4w="]:
    out = subprocess.run(["openssl", "enc", "-d", "-aes-128-ecb", "-K", key.encode().hex()],
                         input=base64.b64decode(c), capture_output=True)
    print(c, "->", out.stdout.decode(errors="replace") or out.stderr.decode())
