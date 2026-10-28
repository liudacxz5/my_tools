"""
游戏房间管理 API - 内存存储
支持创建/加入/离开房间、准备就绪、房主开始游戏、斗地主完整玩法
"""
import uuid
import random
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.app.api.deps import get_current_user
from backend.app.models.user import User
from backend.app.services.doudizhu_ai import (
    is_ai_player, try_ai_turn, ai_bid_score,
)

router = APIRouter()

# ============================================================
# 数据模型
# ============================================================

class RoomPlayer(BaseModel):
    username: str
    ready: bool = False
    joined_at: str = ""
    is_ai: bool = False

class RoomDetailResponse(BaseModel):
    id: str
    host: str
    players: List[RoomPlayer]
    status: str  # "waiting" | "playing" | "finished"
    created_at: str
    max_players: int = 3

class GameStateResponse(BaseModel):
    phase: str  # "bidding" | "playing" | "finished"
    hands: Dict[str, List[str]]  # 当前各玩家手牌 {username: [cardStr, ...]}
    landlord_cards: List[str]  # 底牌
    landlord: str  # 地主
    current_player: str  # 当前轮到的玩家
    last_play: dict  # {"player": str, "cards": [...], "type": str}
    bid_scores: Dict[str, int]
    current_bidder: str
    bid_record: List[dict]
    pass_count: int
    winner: str
    player_order: List[str]  # 玩家顺序

class BidRequest(BaseModel):
    score: int  # 0=不叫, 1/2/3=叫分

class PlayRequest(BaseModel):
    cards: List[str]  # 出的牌列表

# ============================================================
# 内存存储 (线程安全)
# ============================================================
rooms_db: Dict[str, dict] = {}
rooms_lock = threading.Lock()

MAX_PLAYERS = 3

# 扑克牌定义
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2"]
RANK_VALUES = {r: i for i, r in enumerate(RANKS)}  # 3=0 ... 2=12
SMALL_JOKER = "🃏小王"
BIG_JOKER = "🃏大王"


def _create_deck() -> List[str]:
    """创建一副54张牌"""
    deck = [f"{suit}{rank}" for suit in SUITS for rank in RANKS]
    deck.append(SMALL_JOKER)
    deck.append(BIG_JOKER)
    return deck


def _card_rank(card: str) -> int:
    """获取牌的数值大小 (3=0, 4=1, ..., A=11, 2=12, 小王=13, 大王=14)"""
    if card == SMALL_JOKER:
        return 13
    if card == BIG_JOKER:
        return 14
    # 去掉花色，取 rank
    rank_str = card[1:]  # 去掉 ♠♥♦♣
    return RANK_VALUES.get(rank_str, 0)


def _get_rank_str(card: str) -> str:
    """获取牌的点数字符串"""
    if card in (SMALL_JOKER, BIG_JOKER):
        return card
    return card[1:]


def _analyze_cards(cards: List[str]) -> Optional[dict]:
    """
    分析牌型，如果不是合法牌型返回 None
    返回: {"type": str, "main_rank": int, "len": int}
    type: single/pair/triple/triple_one/triple_two/straight/
          consecutive_pairs/airplane/airplane_single/airplane_pair/
          bomb/rocket
    """
    if not cards:
        return None

    n = len(cards)
    rank_counts: Dict[str, int] = {}
    for c in cards:
        r = _get_rank_str(c)
        rank_counts[r] = rank_counts.get(r, 0) + 1

    ranks_sorted = sorted(rank_counts.keys(), key=lambda r: _card_rank(r[0] if r in (SMALL_JOKER, BIG_JOKER) else "♠" + r))

    # 火箭 (双王)
    if set(cards) == {SMALL_JOKER, BIG_JOKER}:
        return {"type": "rocket", "main_rank": 14, "len": 2}

    # 炸弹 (4张相同)
    if n == 4 and len(rank_counts) == 1:
        r = list(rank_counts.keys())[0]
        return {"type": "bomb", "main_rank": _card_rank("♠" + r), "len": 4}

    # 单张
    if n == 1:
        return {"type": "single", "main_rank": _card_rank(cards[0]), "len": 1}

    # 对子
    if n == 2 and len(rank_counts) == 1:
        r = list(rank_counts.keys())[0]
        return {"type": "pair", "main_rank": _card_rank("♠" + r), "len": 2}

    # 三张
    if n == 3 and len(rank_counts) == 1:
        r = list(rank_counts.keys())[0]
        return {"type": "triple", "main_rank": _card_rank("♠" + r), "len": 3}

    # 三带一
    if n == 4:
        triple_rank = None
        for r, cnt in rank_counts.items():
            if cnt == 3:
                triple_rank = r
        if triple_rank:
            return {"type": "triple_one", "main_rank": _card_rank("♠" + triple_rank), "len": 4}

    # 三带二
    if n == 5:
        triple_rank = None
        pair_rank = None
        for r, cnt in rank_counts.items():
            if cnt == 3:
                triple_rank = r
            elif cnt == 2:
                pair_rank = r
        if triple_rank and pair_rank:
            return {"type": "triple_two", "main_rank": _card_rank("♠" + triple_rank), "len": 5}

    # 顺子 (5张及以上连续单张，3-A之间，不含2和王)
    if n >= 5:
        singles = [r for r, cnt in rank_counts.items() if cnt == 1]
        if len(singles) == n:
            rank_vals = sorted([_card_rank("♠" + r) for r in singles])
            # 不能包含2(12)和王(13,14)
            if all(0 <= v <= 11 for v in rank_vals):
                if all(rank_vals[i] + 1 == rank_vals[i + 1] for i in range(len(rank_vals) - 1)):
                    return {"type": "straight", "main_rank": rank_vals[-1], "len": n}

    # 连对 (3对及以上连续对子)
    if n >= 6 and n % 2 == 0:
        pairs = [r for r, cnt in rank_counts.items() if cnt == 2]
        if len(pairs) == n // 2:
            rank_vals = sorted([_card_rank("♠" + r) for r in pairs])
            if all(0 <= v <= 11 for v in rank_vals):
                if all(rank_vals[i] + 1 == rank_vals[i + 1] for i in range(len(rank_vals) - 1)):
                    return {"type": "consecutive_pairs", "main_rank": rank_vals[-1], "len": n}

    # 飞机 (2组及以上连续三张)
    triples = [r for r, cnt in rank_counts.items() if cnt >= 3]
    if len(triples) >= 2:
        # 提取连续三张的rank值
        triples_vals = sorted([_card_rank("♠" + r) for r in triples])
        # 找最长的连续序列
        best_seq = []
        cur_seq = [triples_vals[0]]
        for i in range(1, len(triples_vals)):
            if triples_vals[i] == cur_seq[-1] + 1:
                cur_seq.append(triples_vals[i])
            else:
                if len(cur_seq) >= 2 and len(cur_seq) > len(best_seq):
                    best_seq = cur_seq
                cur_seq = [triples_vals[i]]
        if len(cur_seq) >= 2 and len(cur_seq) > len(best_seq):
            best_seq = cur_seq

        if len(best_seq) >= 2:
            main_rank = best_seq[-1]
            # 飞机不带 (所有三张必须有刚好3张)
            if n == len(best_seq) * 3:
                valid = all(rank_counts[_rank_val_to_str(v)] == 3 for v in best_seq)
                if valid:
                    return {"type": "airplane", "main_rank": main_rank, "len": n}

            # 飞机带单 (n组三张 + n张单牌)
            if n == len(best_seq) * 4:
                remaining = n - len(best_seq) * 3
                if remaining == len(best_seq):
                    return {"type": "airplane_single", "main_rank": main_rank, "len": n}

            # 飞机带对 (n组三张 + n对)
            if n == len(best_seq) * 5:
                remaining = n - len(best_seq) * 3
                if remaining == len(best_seq) * 2:
                    return {"type": "airplane_pair", "main_rank": main_rank, "len": n}

    return None


def _rank_val_to_str(v: int) -> str:
    """数值转rank字符串"""
    if v == 13:
        return SMALL_JOKER
    if v == 14:
        return BIG_JOKER
    return RANKS[v]


def _room_to_response(room: dict) -> RoomDetailResponse:
    return RoomDetailResponse(
        id=room["id"],
        host=room["host"],
        players=[RoomPlayer(**p) for p in room["players"]],
        status=room["status"],
        created_at=room["created_at"],
        max_players=MAX_PLAYERS,
    )


def _get_game_state(room: dict, username: str) -> dict:
    """获取当前用户视角的游戏状态"""
    gs = room.get("game_state")
    if not gs:
        return {"phase": "waiting"}
    # 只返回当前用户的手牌
    my_hand = sorted(gs["hands"].get(username, []), key=_card_rank)
    result = {
        "phase": gs["phase"],
        "my_hand": my_hand,
        "my_hand_count": len(my_hand),
        "landlord_cards": gs["landlord_cards"] if gs["phase"] == "finished" else (
            gs["landlord_cards"] if gs.get("landlord") else []
        ),
        "landlord": gs.get("landlord", ""),
        "current_player": gs.get("current_player", ""),
        "last_play": gs.get("last_play"),
        "bid_scores": gs.get("bid_scores", {}),
        "current_bidder": gs.get("current_bidder", ""),
        "bid_record": gs.get("bid_record", []),
        "pass_count": gs.get("pass_count", 0),
        "winner": gs.get("winner", ""),
        "player_order": gs.get("player_order", []),
        # 其他玩家手牌数
        "other_hand_counts": {
            p["username"]: len(gs["hands"].get(p["username"], []))
            for p in room["players"] if p["username"] != username
        },
        # 玩家 AI 标记
        "player_is_ai": {
            p["username"]: p.get("is_ai", False)
            for p in room["players"]
        },
        # 是否当前玩家的回合
        "is_my_turn": gs.get("current_player") == username,
        "is_bidding": gs.get("phase") == "bidding" and gs.get("current_bidder") == username,
    }
    return result


# ============================================================
# 房间管理 API
# ============================================================

@router.get("/rooms", response_model=List[RoomDetailResponse])
def list_rooms(current_user: User = Depends(get_current_user)):
    """获取所有等待中的房间列表"""
    with rooms_lock:
        result = []
        for room in rooms_db.values():
            if room["status"] == "waiting":
                result.append(_room_to_response(room))
        return result


@router.post("/rooms/{room_id}/add-ai")
def add_ai_player(room_id: str, current_user: User = Depends(get_current_user)):
    """向房间添加电脑玩家"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        if room["status"] != "waiting":
            raise HTTPException(status_code=400, detail="游戏已开始")
        if room["host"] != current_user.username:
            raise HTTPException(status_code=403, detail="只有房主才能添加电脑")
        if len(room["players"]) >= MAX_PLAYERS:
            raise HTTPException(status_code=400, detail="房间已满")
        # 生成唯一 AI 名称
        existing_ai = sum(1 for p in room["players"] if p.get("is_ai"))
        ai_name = f"AI_{existing_ai + 1}"
        room["players"].append({
            "username": ai_name, "ready": True, "is_ai": True,
            "joined_at": datetime.now().isoformat()
        })
        return _room_to_response(room)


@router.post("/rooms", response_model=RoomDetailResponse)
def create_room(current_user: User = Depends(get_current_user)):
    """创建新房间"""
    with rooms_lock:
        for room in rooms_db.values():
            if room["status"] == "waiting":
                for p in room["players"]:
                    if p["username"] == current_user.username:
                        raise HTTPException(status_code=400, detail=f"你已在房间 [{room['id'][:8]}] 中，请先离开")
        room_id = str(uuid.uuid4())[:8]
        room = {
            "id": room_id,
            "host": current_user.username,
            "players": [{"username": current_user.username, "ready": False, "joined_at": datetime.now().isoformat()}],
            "status": "waiting",
            "created_at": datetime.now().isoformat(),
            "game_state": None,
        }
        rooms_db[room_id] = room
        return _room_to_response(room)


@router.post("/rooms/{room_id}/join", response_model=RoomDetailResponse)
def join_room(room_id: str, current_user: User = Depends(get_current_user)):
    """加入房间"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        if room["status"] != "waiting":
            raise HTTPException(status_code=400, detail="房间已开始或已结束")
        for rid, r in rooms_db.items():
            if rid != room_id and r["status"] == "waiting":
                for p in r["players"]:
                    if p["username"] == current_user.username:
                        raise HTTPException(status_code=400, detail=f"你已在房间 [{rid[:8]}] 中，请先离开")
        for p in room["players"]:
            if p["username"] == current_user.username:
                return _room_to_response(room)
        if len(room["players"]) >= MAX_PLAYERS:
            raise HTTPException(status_code=400, detail="房间已满 (最多3人)")
        room["players"].append({"username": current_user.username, "ready": False, "joined_at": datetime.now().isoformat()})
        return _room_to_response(room)


@router.post("/rooms/{room_id}/leave", response_model=RoomDetailResponse)
def leave_room(room_id: str, current_user: User = Depends(get_current_user)):
    """离开房间"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        room["players"] = [p for p in room["players"] if p["username"] != current_user.username]
        if not room["players"]:
            del rooms_db[room_id]
            raise HTTPException(status_code=200, detail="房间已解散")
        if room["host"] == current_user.username:
            room["host"] = room["players"][0]["username"]
        return _room_to_response(room)


@router.post("/rooms/{room_id}/ready", response_model=RoomDetailResponse)
def toggle_ready(room_id: str, current_user: User = Depends(get_current_user)):
    """切换准备状态"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        if room["status"] != "waiting":
            raise HTTPException(status_code=400, detail="房间已开始或已结束")
        for p in room["players"]:
            if p["username"] == current_user.username:
                p["ready"] = not p["ready"]
                break
        else:
            raise HTTPException(status_code=400, detail="你不在该房间中")
        return _room_to_response(room)


@router.post("/rooms/{room_id}/start", response_model=RoomDetailResponse)
def start_game(room_id: str, current_user: User = Depends(get_current_user)):
    """房主开始游戏 - 发牌并进入叫地主阶段"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        if room["host"] != current_user.username:
            raise HTTPException(status_code=403, detail="只有房主才能开始游戏")
        if room["status"] != "waiting":
            raise HTTPException(status_code=400, detail="游戏已经开始或已结束")
        if len(room["players"]) < MAX_PLAYERS:
            raise HTTPException(status_code=400, detail=f"需要 {MAX_PLAYERS} 人才能开始，请先添加电脑玩家")
        if not all(p["ready"] for p in room["players"]):
            raise HTTPException(status_code=400, detail="还有玩家未准备就绪")

        # 发牌
        deck = _create_deck()
        random.shuffle(deck)
        player_names = [p["username"] for p in room["players"]]
        # 随机起始叫牌人
        first_bidder = random.choice(player_names)
        bidder_idx = player_names.index(first_bidder)

        hands = {pn: deck[i * 17:(i + 1) * 17] for i, pn in enumerate(player_names)}
        landlord_cards = deck[51:]

        room["status"] = "playing"
        room["game_state"] = {
            "phase": "bidding",
            "hands": hands,
            "landlord_cards": landlord_cards,
            "landlord": "",
            "current_player": "",
            "last_play": None,
            "bid_scores": {pn: 0 for pn in player_names},
            "current_bidder": first_bidder,
            "bid_record": [],
            "pass_count": 0,
            "winner": "",
            "player_order": player_names,
        }

        # 自动触发 AI 叫地主 (循环直到轮到真人)
        gs = room["game_state"]
        while room["status"] == "playing" and gs["phase"] == "bidding" and is_ai_player(gs["current_bidder"]):
            try_ai_turn(room, gs)
        # 自动触发 AI 出牌 (如果地主是 AI)
        if room["status"] == "playing" and gs["phase"] == "playing" and is_ai_player(gs["current_player"]):
            try_ai_turn(room, gs)

        return _room_to_response(room)


@router.post("/rooms/{room_id}/bid")
def bid_landlord(room_id: str, req: BidRequest, current_user: User = Depends(get_current_user)):
    """叫地主 (score: 0=不叫, 1/2/3=叫分)"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        gs = room.get("game_state")
        if not gs or gs["phase"] != "bidding":
            raise HTTPException(status_code=400, detail="不在叫地主阶段")
        if gs["current_bidder"] != current_user.username:
            raise HTTPException(status_code=400, detail="还没轮到你叫地主")
        if req.score not in (0, 1, 2, 3):
            raise HTTPException(status_code=400, detail="叫分只能是 0/1/2/3")

        gs["bid_scores"][current_user.username] = req.score
        gs["bid_record"].append({"player": current_user.username, "score": req.score})

        player_names = gs["player_order"]
        cur_idx = player_names.index(current_user.username)

        # 检查叫地主是否结束
        max_score = max(gs["bid_scores"].values())
        bid_count = sum(1 for s in gs["bid_scores"].values() if s > 0)
        pass_count = sum(1 for s in gs["bid_scores"].values() if s == 0)

        # 有人叫3分，直接结束
        if req.score == 3:
            gs["landlord"] = current_user.username
            _finish_bidding(room, gs)
            # 如果地主是 AI，触发 AI 出牌
            if gs["phase"] == "playing":
                while room["status"] == "playing" and gs["phase"] == "playing" and is_ai_player(gs["current_player"]):
                    try_ai_turn(room, gs)
            return _get_game_state(room, current_user.username)

        # 三个人都叫过了
        if len(gs["bid_record"]) >= 3:
            if max_score == 0:
                # 无人叫地主，重新发牌
                return _reset_game(room)
            # 找最高分
            best_player = max(gs["bid_scores"], key=lambda k: gs["bid_scores"][k])
            gs["landlord"] = best_player
            _finish_bidding(room, gs)
            # 如果地主是 AI，触发 AI 出牌
            if gs["phase"] == "playing":
                while room["status"] == "playing" and gs["phase"] == "playing" and is_ai_player(gs["current_player"]):
                    try_ai_turn(room, gs)
            return _get_game_state(room, current_user.username)

        # 轮转下一个叫牌人
        next_idx = (cur_idx + 1) % 3
        gs["current_bidder"] = player_names[next_idx]

        # 如果下一个是 AI，自动叫
        while room["status"] == "playing" and gs["phase"] == "bidding" and is_ai_player(gs["current_bidder"]):
            try_ai_turn(room, gs)
        # 叫地主结束后，如果轮到 AI 出牌
        if room["status"] == "playing" and gs["phase"] == "playing" and is_ai_player(gs["current_player"]):
            try_ai_turn(room, gs)

        return _get_game_state(room, current_user.username)


def _finish_bidding(room: dict, gs: dict):
    """叫地主结束，地主获得底牌，进入出牌阶段"""
    landlord = gs["landlord"]
    gs["hands"][landlord].extend(gs["landlord_cards"])
    gs["phase"] = "playing"
    gs["current_player"] = landlord
    gs["last_play"] = None
    gs["pass_count"] = 0


def _reset_game(room: dict):
    """无人叫地主，重新发牌"""
    room["status"] = "waiting"
    room["game_state"] = None
    for p in room["players"]:
        if not p.get("is_ai"):
            p["ready"] = False
    return {"phase": "reset", "message": "无人叫地主，游戏重新开始，请重新准备"}


@router.post("/rooms/{room_id}/play")
def play_cards(room_id: str, req: PlayRequest, current_user: User = Depends(get_current_user)):
    """出牌"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        gs = room.get("game_state")
        if not gs or gs["phase"] != "playing":
            raise HTTPException(status_code=400, detail="不在出牌阶段")
        if gs["current_player"] != current_user.username:
            raise HTTPException(status_code=400, detail="还没轮到你出牌")

        hand = gs["hands"].get(current_user.username, [])
        play_cards_list = req.cards

        # 检查出的牌是否在手牌中
        for c in play_cards_list:
            if c not in hand:
                raise HTTPException(status_code=400, detail=f"你没有这张牌: {c}")

        # 分析牌型
        analysis = _analyze_cards(play_cards_list)
        if not analysis:
            raise HTTPException(status_code=400, detail="无效牌型")

        # 检查能否压过上家
        last_play = gs.get("last_play")
        if last_play:
            last_analysis = last_play.get("analysis")
            if last_analysis:
                can_beat = False
                # 火箭最大
                if analysis["type"] == "rocket":
                    can_beat = True
                # 炸弹可以压非炸弹 (火箭除外)
                elif analysis["type"] == "bomb":
                    if last_analysis["type"] not in ("bomb", "rocket"):
                        can_beat = True
                    elif last_analysis["type"] == "bomb" and analysis["main_rank"] > last_analysis["main_rank"]:
                        can_beat = True
                # 同类型，且长度相同，且主rank更大
                elif analysis["type"] == last_analysis["type"] and analysis["len"] == last_analysis["len"]:
                    if analysis["main_rank"] > last_analysis["main_rank"]:
                        can_beat = True

                if not can_beat:
                    raise HTTPException(status_code=400, detail="打不过上家出的牌")

        # 出手牌
        for c in play_cards_list:
            hand.remove(c)

        gs["last_play"] = {"player": current_user.username, "cards": play_cards_list, "analysis": analysis}
        gs["pass_count"] = 0

        # 检查胜利
        if len(hand) == 0:
            _end_game(room, gs, current_user.username)
            return _get_game_state(room, current_user.username)

        # 轮到下一个
        _next_player(room, gs, current_user.username)

        # 如果下一个是 AI，自动出牌
        while room["status"] == "playing" and gs["phase"] == "playing" and is_ai_player(gs["current_player"]):
            try_ai_turn(room, gs)
            if gs["phase"] == "finished":
                break

        return _get_game_state(room, current_user.username)


@router.post("/rooms/{room_id}/pass")
def pass_turn(room_id: str, current_user: User = Depends(get_current_user)):
    """过牌"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        gs = room.get("game_state")
        if not gs or gs["phase"] != "playing":
            raise HTTPException(status_code=400, detail="不在出牌阶段")
        if gs["current_player"] != current_user.username:
            raise HTTPException(status_code=400, detail="还没轮到你")

        last_play = gs.get("last_play")
        if not last_play:
            raise HTTPException(status_code=400, detail="你是首家，必须出牌")

        gs["pass_count"] += 1
        _next_player(room, gs, current_user.username)

        # 如果下一个是 AI，自动出牌
        while room["status"] == "playing" and gs["phase"] == "playing" and is_ai_player(gs["current_player"]):
            try_ai_turn(room, gs)
            if gs["phase"] == "finished":
                break

        return _get_game_state(room, current_user.username)


def _next_player(room: dict, gs: dict, current_username: str):
    """轮到下一个玩家"""
    player_names = gs["player_order"]
    cur_idx = player_names.index(current_username)
    next_idx = (cur_idx + 1) % 3

    # 如果连续两人过牌，则下家获得自由出牌权
    if gs["pass_count"] >= 2:
        gs["last_play"] = None
        gs["pass_count"] = 0

    gs["current_player"] = player_names[next_idx]


def _end_game(room: dict, gs: dict, winner: str):
    """游戏结束"""
    gs["phase"] = "finished"
    gs["winner"] = winner
    gs["current_player"] = ""
    gs["landlord_cards"] = gs.get("landlord_cards", [])


@router.get("/rooms/{room_id}")
def get_room_detail(room_id: str, current_user: User = Depends(get_current_user)):
    """获取房间详情 + 游戏状态"""
    with rooms_lock:
        room = rooms_db.get(room_id)
        if not room:
            raise HTTPException(status_code=404, detail="房间不存在")
        base = _room_to_response(room).model_dump()
        gs = _get_game_state(room, current_user.username)
        base["game"] = gs
        return base
