from fastapi.testclient import TestClient
from app.main import app
from app.store import db
import pytest
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv("DB_PATH",str(tmp_path/"test.db"))
    monkeypatch.setenv("MOCK_LLM","1")
    return TestClient(app)
def submit(client, date="2025-01-10", text="Synthetic disputed card charge", channel="phone"):
    return client.post("/complaints",data={"text":text,"received_date":date,"channel":channel})
def test_record(client):
    r=submit(client)
    assert r.status_code==200 and "Synthetic disputed card charge" in r.text and "2025-01-10" in r.text and "phone" in r.text
    assert r.url.path=="/complaints/1"
    with db() as conn: assert conn.execute("SELECT count(*) FROM complaints").fetchone()[0]==1
def test_deadlines(client):
    from app.deadline import deadline_for,days_remaining
    from datetime import date
    d=date.fromisoformat
    assert deadline_for(d("2027-01-10"))==d("2027-03-07")
    assert deadline_for(d("2028-01-10"))==d("2028-03-06")
    assert deadline_for(d("2027-11-15"))==d("2028-01-10")
    assert days_remaining(d("2027-01-10"),d("2027-02-21"))==14
    assert days_remaining(d("2027-01-10"),d("2027-03-10"))==-3
    assert "cannot be in the future" in submit(client,"2099-01-01").text
    assert "OVERDUE" in submit(client).text
def test_classification(client):
    r=submit(client,text="SYNTHETIC. I dispute an annual credit card fee")
    assert all(k in r.text for k in ("credit_card","fees_charges","medium","vulnerability","Synthetic keyword classification"))
def test_pending_and_retry(client,monkeypatch):
    monkeypatch.setenv("MOCK_LLM","0")
    monkeypatch.delenv("NAI_BASE_URL",raising=False)
    r=submit(client)
    assert "classification pending" in r.text
    monkeypatch.setenv("MOCK_LLM","1")
    assert "classification pending" not in client.post("/complaints/1/retry").text
def test_letter(client):
    from app.letter import draft_for,valid_draft
    from datetime import date
    draft=draft_for({"text":"Synthetic annual fee","received_date":"2027-01-10"})
    assert "March 7, 2027" in draft and valid_draft(draft,date(2027,1,10))
    assert not valid_draft(draft+" We will refund.",date(2027,1,10))
    assert "Draft acknowledgement" in submit(client).text
def test_decisions(client):
    submit(client)
    for action in ("approve","edit","reject"):
        r=client.post("/complaints/1/decision",data={"actor":"Synthetic reviewer","action":action,"edited":"Invalid draft"})
        assert r.status_code==200 and "Synthetic reviewer" in r.text
    assert "Needs edit" in r.text and 'value="approve"' not in r.text
    assert client.post("/complaints/1/decision",data={"actor":"Reviewer","action":"approve"}).status_code==400
    with db() as conn:
        assert [r["action"] for r in conn.execute("SELECT * FROM audit ORDER BY id")]==["approve","edit","reject"]
        assert conn.execute("SELECT status FROM complaints").fetchone()[0]=="rejected"
def test_queue(client):
    submit(client,"2025-01-12","Synthetic account 123456789012")
    submit(client,"2025-01-10","Earlier synthetic complaint")
    assert client.get("/").text.index("Complaint 2")<client.get("/").text.index("Complaint 1")
    r=client.get("/api/complaints")
    assert [x["id"] for x in r.json()]==[2,1] and "123456789012" not in r.text and "[MASKED]" in r.text

def test_systemic_hint(client):
    text="Synthetic disputed annual credit card fee"
    assert "Possible systemic issue" not in submit(client,"2025-01-10",text).text
    assert "Possible systemic issue" not in submit(client,"2025-01-11",text).text
    assert "Possible systemic issue: 3 similar complaints" in submit(client,"2025-01-12",text).text
    assert "Possible systemic issue" not in submit(client,"2025-03-01",text).text
