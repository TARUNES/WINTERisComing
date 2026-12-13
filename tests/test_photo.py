"""Operator fault photo: upload, fetch, delete, and that it is additive."""
# 1x1 PNG
PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)
SID = "abc123def456"


def test_upload_fetch_delete_photo(fresh):
    c = fresh.client
    # upload
    r = c.post(f"/session/{SID}/photo", files={"file": ("fault.png", PNG, "image/png")})
    assert r.status_code == 200, r.text
    assert r.json()["ok"] is True
    # the service can find it
    assert fresh.service.session_photo(SID) is not None
    # fetch it back
    g = c.get(f"/session/{SID}/photo")
    assert g.status_code == 200
    assert g.headers["content-type"] == "image/jpeg"
    # delete it
    d = c.delete(f"/session/{SID}/photo")
    assert d.status_code == 200 and d.json()["deleted"] is True
    assert fresh.service.session_photo(SID) is None
    assert c.get(f"/session/{SID}/photo").status_code == 404


def test_rejects_non_image(fresh):
    r = fresh.client.post(f"/session/{SID}/photo",
                          files={"file": ("x.txt", b"hello", "text/plain")})
    assert r.status_code == 415


def test_fetch_missing_is_404(fresh):
    assert fresh.client.get("/session/nope999/photo").status_code == 404


def test_notify_accepts_image_path_without_error(fresh):
    # send_whatsapp must accept image_path and never raise, even if the file is
    # missing and Telegram is not configured (it just logs/stubs as usual).
    svc = fresh.service
    out = svc.send_whatsapp(svc.conn, "+910000000000", "Murugan", "WO test",
                            image_path="/does/not/exist.jpg")
    assert "id" in out and out["recipient_name"] == "Murugan"
