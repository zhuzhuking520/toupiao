# -*- coding: utf-8 -*-
"""WebVote 后端单元测试 / 集成测试

使用 FastAPI TestClient + 内存 SQLite，通过依赖覆盖注入独立测试库，
不污染真实的 webvote.db。运行方式（在 backend 目录）：pytest -q
"""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app

# 内存数据库：StaticPool 让所有连接共享同一个内存库
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(bind=test_engine)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

DEADLINE = (datetime.now() + timedelta(days=7)).isoformat()


def register(username, password="Passw0rd"):
    return client.post(
        "/api/auth/register", json={"username": username, "password": password}
    )


def login(username, password="Passw0rd"):
    return client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def token_of(username, password="Passw0rd"):
    register(username, password)  # 若已存在会 409，忽略即可
    return login(username, password).json()["token"]


def create_vote(token, title="测试投票", vote_type="single", max_choices=1,
                anonymous=True, deadline=DEADLINE, options=None):
    payload = {
        "title": title,
        "description": "单元测试创建",
        "vote_type": vote_type,
        "max_choices": max_choices,
        "anonymous": anonymous,
        "deadline": deadline,
        "options": options or [{"content": "选项A"}, {"content": "选项B"}],
    }
    return client.post("/api/votes", json=payload, headers=auth(token))


# ---------- 认证模块 ----------
def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_register_success():
    r = register("user_a")
    assert r.status_code == 201
    assert r.json()["username"] == "user_a"
    assert "password" not in r.json()


def test_register_duplicate():
    register("user_dup")
    r = register("user_dup")
    assert r.status_code == 409


def test_login_success():
    register("user_login")
    r = login("user_login")
    assert r.status_code == 200
    assert "token" in r.json()


def test_login_wrong_password():
    register("user_wrong")
    r = login("user_wrong", "wrongpass")
    assert r.status_code == 401


def test_no_token_denied():
    r = client.get("/api/votes")
    assert r.status_code == 401


# ---------- 投票创建与列表 ----------
def test_create_vote_and_list():
    t = token_of("creator")
    r = create_vote(t, title="春游地点")
    assert r.status_code == 201
    vote_id = r.json()["id"]
    lst = client.get("/api/votes", headers=auth(t)).json()
    assert any(v["id"] == vote_id for v in lst)


def test_create_vote_past_deadline_rejected():
    t = token_of("creator_past")
    past = (datetime.now() - timedelta(days=1)).isoformat()
    r = create_vote(t, deadline=past)
    assert r.status_code == 422


def test_create_vote_too_few_options_rejected():
    t = token_of("creator_opt")
    r = create_vote(t, options=[{"content": "只有一个"}])
    assert r.status_code == 422


# ---------- 提交投票 ----------
def _vote_with_option_ids(token, title, vote_type="single", anonymous=True):
    r = create_vote(token, title=title, vote_type=vote_type, anonymous=anonymous)
    vid = r.json()["id"]
    detail = client.get(f"/api/votes/{vid}", headers=auth(token)).json()
    return vid, [o["id"] for o in detail["options"]]


def test_ballot_success():
    creator = token_of("ballot_creator")
    voter = token_of("ballot_voter")
    vid, opts = _vote_with_option_ids(creator, "单选投票")
    r = client.post(
        f"/api/votes/{vid}/ballot", json={"option_ids": [opts[0]]}, headers=auth(voter)
    )
    assert r.status_code == 201 and r.json()["voted"] is True


def test_ballot_duplicate_rejected():
    creator = token_of("dup_creator")
    voter = token_of("dup_voter")
    vid, opts = _vote_with_option_ids(creator, "防重复")
    client.post(f"/api/votes/{vid}/ballot", json={"option_ids": [opts[0]]},
                headers=auth(voter))
    r = client.post(f"/api/votes/{vid}/ballot", json={"option_ids": [opts[1]]},
                    headers=auth(voter))
    assert r.status_code == 409


def test_ballot_exceed_limit_rejected():
    creator = token_of("limit_creator")
    voter = token_of("limit_voter")
    vid, opts = _vote_with_option_ids(creator, "单选超限")
    r = client.post(f"/api/votes/{vid}/ballot", json={"option_ids": opts[:2]},
                    headers=auth(voter))
    assert r.status_code == 422


def test_ballot_invalid_option_rejected():
    creator = token_of("invalid_creator")
    voter = token_of("invalid_voter")
    vid, _ = _vote_with_option_ids(creator, "无效选项")
    r = client.post(f"/api/votes/{vid}/ballot", json={"option_ids": [999999]},
                    headers=auth(voter))
    assert r.status_code == 422


# ---------- 结果统计 ----------
def test_result_anonymous_no_voter_names():
    creator = token_of("res_creator")
    voter = token_of("res_voter")
    vid, opts = _vote_with_option_ids(creator, "匿名结果", anonymous=True)
    client.post(f"/api/votes/{vid}/ballot", json={"option_ids": [opts[0]]},
                headers=auth(voter))
    res = client.get(f"/api/votes/{vid}/result", headers=auth(creator)).json()
    assert res["anonymous"] is True
    assert res["total_voters"] == 1
    assert all(o["voters"] == [] for o in res["options"])


def test_result_realname_has_voter_names():
    creator = token_of("rn_creator")
    voter = token_of("rn_voter")
    vid, opts = _vote_with_option_ids(creator, "实名结果", anonymous=False)
    client.post(f"/api/votes/{vid}/ballot", json={"option_ids": [opts[0]]},
                headers=auth(voter))
    res = client.get(f"/api/votes/{vid}/result", headers=auth(creator)).json()
    assert res["anonymous"] is False
    assert "rn_voter" in res["options"][0]["voters"]


# ---------- 权限控制 ----------
def test_close_only_by_creator():
    creator = token_of("close_creator")
    other = token_of("close_other")
    vid, _ = _vote_with_option_ids(creator, "关闭权限")
    r = client.patch(f"/api/votes/{vid}/close", headers=auth(other))
    assert r.status_code == 403
    r2 = client.patch(f"/api/votes/{vid}/close", headers=auth(creator))
    assert r2.status_code == 200 and r2.json()["status"] == "closed"


def test_delete_only_by_creator():
    creator = token_of("del_creator")
    other = token_of("del_other")
    vid, _ = _vote_with_option_ids(creator, "删除权限")
    assert client.delete(f"/api/votes/{vid}", headers=auth(other)).status_code == 403
    assert client.delete(f"/api/votes/{vid}", headers=auth(creator)).status_code == 200
