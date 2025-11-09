import cv2, time
print("[TEST] Opening camera…")
def try_open():
    for flag in [cv2.CAP_DSHOW, 0]:
        for idx in [0,1,2]:
            cap = cv2.VideoCapture(idx, flag) if flag else cv2.VideoCapture(idx)
            if cap.isOpened():
                return cap, idx, ("CAP_DSHOW" if flag==cv2.CAP_DSHOW else "DEFAULT")
            cap.release()
    return None, None, None

cap, idx, mode = try_open()
if cap is None:
    print("[TEST] Could not open any camera. Check Windows camera privacy settings and close apps using the camera (Zoom/Teams/Discord).")
    raise SystemExit(1)
print(f"[TEST] Camera opened on index {idx} ({mode}). Press Q to quit.")
while True:
    ok, frame = cap.read()
    if not ok: print("[TEST] read() failed"); break
    cv2.putText(frame, "Cam OK - press Q", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
    cv2.imshow("Camera Test", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): break
cap.release(); cv2.destroyAllWindows()

