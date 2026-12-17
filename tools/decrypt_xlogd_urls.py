"""Decrypt xlogd's server URLs: key = XOR-decode(com.jar.a.a.a) as hex, AES/ECB/PKCS5 (Java "AES" default)."""
import base64, subprocess
X = b'sijifniwu9nwnfl'
def xd(s): b = base64.b64decode(s); return bytes(c ^ X[i % 15] for i, c in enumerate(b)).decode()
key_hex = xd("RFBdW19cXUNAeipPXSNcQ1AsUVMqK0YzClxDXF9eQS0=")
print("AES key (hex):", key_hex)
urls = ["089wSFNl01RD936EYEyY52PbEP/BHAqu5Yik0gJWY+c2bQHSOatrSHzL34+2aEVF",
        "089wSFNl01RD936EYEyY52PbEP/BHAqu5Yik0gJWY+f+6h/HJ5GUfI73j226TY30",
        "089wSFNl01RD936EYEyY52PbEP/BHAqu5Yik0gJWY+f5aY8pfWfsUhBpVDy3sjFD",
        "089wSFNl01RD936EYEyY52PbEP/BHAqu5Yik0gJWY+fY5rNPkZPj5EMJksZgocEL",
        "089wSFNl01RD936EYEyY59VIrheMeMiYJyE5LTPHSx8QAPYPj48mph2K6o5AOmDS",
        "nVGslL5Gbgj/UKNQMH8Ojnxz3VHWdu/BV5oFx4OzfTlskS0ikJwGtihuwXWb3OXt"]
mode = {16: "-aes-128-ecb", 24: "-aes-192-ecb", 32: "-aes-256-ecb"}[len(key_hex) // 2]
for u in urls:
    r = subprocess.run(["openssl", "enc", "-d", mode, "-K", key_hex], input=base64.b64decode(u), capture_output=True)
    print(u[:20] + "…", "->", r.stdout.decode(errors="replace") or r.stderr.decode().strip())
