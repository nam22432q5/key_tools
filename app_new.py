from key import init_firebase, verify_license
import sys

init_firebase()

if not verify_license():
    sys.exit(0)