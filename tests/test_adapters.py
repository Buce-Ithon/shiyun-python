"""适配器归一化测试：覆盖各数据集的字段差异与嵌套形态。"""

from __future__ import annotations

import json

from shiyun.ingest import adapters


def _write(tmp_path, name, data):
    p = tmp_path / name
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def test_tang_adapter(tmp_path):
    (tmp_path / "全唐诗").mkdir()
    _write(tmp_path / "全唐诗", "poet.tang.0.json", [
        {"author": "李白", "paragraphs": ["床前看月光", "疑是地上霜"], "title": "靜夜思", "id": "x"},
    ])
    records = list(adapters._adapter_tang(tmp_path))
    assert len(records) == 1
    assert records[0]["title"] == "靜夜思"
    assert records[0]["lines"] == ["床前看月光", "疑是地上霜"]


def test_songci_rhythmic(tmp_path):
    (tmp_path / "宋词").mkdir()
    _write(tmp_path / "宋词", "ci.song.0.json", [
        {"author": "苏轼", "paragraphs": ["大江东去"], "rhythmic": "念奴娇"},
    ])
    records = list(adapters._adapter_songci(tmp_path))
    assert records[0]["rhythmic"] == "念奴娇"


def test_shijing_content_field(tmp_path):
    (tmp_path / "诗经").mkdir()
    _write(tmp_path / "诗经", "shijing.json", [
        {"title": "关雎", "chapter": "国风", "section": "周南", "content": ["关关雎鸠", "在河之洲"]},
    ])
    records = list(adapters._adapter_shijing(tmp_path))
    assert records[0]["chapter"] == "国风"
    assert records[0]["lines"] == ["关关雎鸠", "在河之洲"]


def test_sishuwujing_dict_shape(tmp_path):
    """四书五经：顶层是 dict 而非 list。"""
    (tmp_path / "四书五经").mkdir()
    _write(tmp_path / "四书五经", "daxue.json", {
        "chapter": "大學", "paragraphs": ["大學之道", "在明明德"],
    })
    records = list(adapters._adapter_sishuwujing(tmp_path))
    assert records[0]["title"] == "大學"
    assert records[0]["lines"][0] == "大學之道"


def test_mengxue_three_levels(tmp_path):
    """蒙学·古文观止：三层嵌套 content → [{title, content:[{chapter,author,paragraphs}]}]。"""
    (tmp_path / "蒙学").mkdir()
    _write(tmp_path / "蒙学", "guwenguanzhi.json", {
        "title": "古文观止",
        "abstract": "",
        "content": [
            {"title": "左傳", "content": [
                {"chapter": "鄭伯克段於鄢", "source": "《左傳》", "author": "先秦：左丘明",
                 "paragraphs": ["初，鄭武公娶于申", "曰武姜"]},
            ]},
        ],
    })
    records = list(adapters._adapter_mengxue(tmp_path))
    assert len(records) == 1
    assert records[0]["title"] == "鄭伯克段於鄢"
    assert records[0]["author"] == "左丘明"  # "先秦：左丘明" → 左丘明
    assert records[0]["lines"][0].startswith("初，鄭")


def test_mengxue_flat_paragraphs(tmp_path):
    """蒙学：直接 paragraphs 字符串列表。"""
    (tmp_path / "蒙学").mkdir()
    _write(tmp_path / "蒙学", "sanzijing.json", {
        "title": "三字经", "author": "王应麟", "tags": "南宋", "paragraphs": ["人之初", "性本善"],
    })
    records = list(adapters._adapter_mengxue(tmp_path))
    assert len(records) == 1
    assert records[0]["title"] == "三字经"
    assert records[0]["lines"] == ["人之初", "性本善"]


def test_youmengying_content_string(tmp_path):
    """幽梦影：content 是单字符串。"""
    (tmp_path / "幽梦影").mkdir()
    _write(tmp_path / "幽梦影", "youmengying.json", [
        {"content": "读经宜冬，其神专也；读史宜夏，其时久也。", "comment": ["曹秋岳曰：可想见其南面百城时。"]},
    ])
    records = list(adapters._adapter_youmengying(tmp_path))
    assert len(records) == 1
    assert isinstance(records[0]["lines"], list)
    assert records[0]["notes"]  # 注释已收集


def test_nalan_para_field(tmp_path):
    """纳兰性德：正文键是 para。"""
    (tmp_path / "纳兰性德").mkdir()
    _write(tmp_path / "纳兰性德", "纳兰性德诗集.json", [
        {"title": "长相思·山一程", "para": ["山一程，水一程"], "author": "纳兰性德"},
    ])
    records = list(adapters._adapter_nalan(tmp_path))
    assert records[0]["lines"] == ["山一程，水一程"]
    assert records[0]["author"] == "纳兰性德"


def test_caocao_default_author(tmp_path):
    """曹操诗集：无 author 字段，默认作者为曹操。"""
    (tmp_path / "曹操诗集").mkdir()
    _write(tmp_path / "曹操诗集", "caocao.json", [
        {"title": "度关山", "paragraphs": ["天地间，人为贵"]},
    ])
    records = list(adapters._adapter_caocao(tmp_path))
    assert records[0]["author"] == "曹操"


def test_yuanqu_dynasty_map(tmp_path):
    """元曲：dynasty 'yuan' → '元'。"""
    (tmp_path / "元曲").mkdir()
    _write(tmp_path / "元曲", "yuanqu.json", [
        {"dynasty": "yuan", "author": "关汉卿", "paragraphs": ["半世为人"], "title": "诈妮子"},
    ])
    records = list(adapters._adapter_yuanqu(tmp_path))
    assert records[0]["dynasty"] == "元"
