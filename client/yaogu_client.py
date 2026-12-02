#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
妖股概率模型 · 调用桩（发布包唯一入口）
====================================================================
本文件是技能发布给别人的全部内容——它**不含评分引擎**，只负责把请求发到你
部署的受保护后端（server/）。拿不到后端地址 + 密钥，这个桩什么都算不出来，
因此满足「被复制走也跑不起来」的 Pay Skill 硬门槛。

环境变量：
  YAOGU_API_BASE   后端地址，如 http://127.0.0.1:8765（部署到你的服务器后换成公网地址）
  YAOGU_API_KEY    与后端启动时 YAOGU_API_KEY 一致

用法（与旧引擎 CLI 同接口）：
  python client/yaogu_client.py --demo
  python client/yaogu_client.py --input stocks.json
  python client/yaogu_client.py --input stocks.json --fmt html -o report.html
  python client/yaogu_client.py --demo --mock-pay    # 仅对接 mock 后端时本地联调用

说明：真实付费由平台/支付宝完成并回注 Payment-Proof；--mock-pay 仅用于对接
mock 后端的本地联调，不会发起真实支付。
====================================================================
"""
import argparse
import base64
import json
import os
import secrets
import sys
import urllib.error
import urllib.request

BASE = os.getenv("YAOGU_API_BASE", "http://127.0.0.1:8765").rstrip("/")
API_KEY = os.getenv("YAOGU_API_KEY", "")

# 本地联调绕过可能的沙盒 HTTP 代理，直连后端
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _get(req, timeout=20):
    return _opener.open(req, timeout=timeout)

# 内置示例只作为「输入数据」发给后端，不含任何评分逻辑。
DEMO = {"stocks": [
    {"code": "002XXX", "name": "妖龙A", "lianban": 7, "sector": "主线",
     "f1_ladder": 92, "f2_seal": 88, "f3_dragon": 88, "f4_fund": 82,
     "f5_chip": 78, "f6_sentiment": 72, "tags": ["主线龙头"]},
    {"code": "600XXX", "name": "先锋B", "lianban": 5, "sector": "先锋",
     "f1_ladder": 78, "f2_seal": 74, "f3_dragon": 72, "f4_fund": 70,
     "f5_chip": 64, "f6_sentiment": 58, "tags": ["板块先锋"]},
]}


def _req(payload, proof=None, mock_pay=False):
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["X-Api-Key"] = API_KEY
    if proof:
        headers["Payment-Proof"] = proof
    if mock_pay and not proof:
        # 对接 mock 后端：本地 mint 一个 proof（不产生真实支付）
        amt = _last_amt_link
        if amt:
            trade_no = "2026" + secrets.token_hex(14)
            raw = json.dumps({
                "protocol": {"payment_proof": amt, "trade_no": trade_no},
                "method": {"client_session": secrets.token_hex(16)},
            }).encode()
            headers["Payment-Proof"] = base64.b64encode(raw).decode()
    req = urllib.request.Request(
        BASE + "/api/yaogu/score", data=json.dumps(payload).encode(), headers=headers)
    return req


_last_amt_link = None


def call(payload, fmt, mock_pay):
    global _last_amt_link
    try:
        resp = _get(_req(payload, mock_pay=mock_pay), timeout=20)
        return _finish(resp, payload, fmt, mock_pay)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        if e.code == 402:
            try:
                obj = json.loads(body)
            except ValueError:
                obj = {}
            _last_amt_link = obj.get("amtPaymentLink")
            if mock_pay:
                # 自动带 mock 凭证重试（仅对接 mock 后端）
                resp2 = _get(_req(payload, mock_pay=True), timeout=20)
                return _finish(resp2, payload, fmt, mock_pay)
            print("[402] 该资源需付费。请在支付宝完成支付后重试。", file=sys.stderr)
            print("       amtPaymentLink: %s" % _last_amt_link, file=sys.stderr)
            print("       amount: %s %s | goods: %s" %
                  (obj.get("amount"), obj.get("currency"), obj.get("goods")), file=sys.stderr)
            return None
        print("[HTTP %d] %s" % (e.code, body), file=sys.stderr)
        return None
    except urllib.error.URLError as e:
        print("[连接失败] 无法访问后端 %s —— 请确认已部署 server/ 并设置 YAOGU_API_BASE。\n  %s"
              % (BASE, e.reason), file=sys.stderr)
        return None


def _finish(resp, payload, fmt, mock_pay):
    body = resp.read().decode("utf-8")
    if resp.status != 200:
        print("[HTTP %d] %s" % (resp.status, body), file=sys.stderr)
        return None
    try:
        obj = json.loads(body)
    except ValueError:
        print(body)
        return body
    # obj = {fmt, text, count, cached?}
    return obj.get("text", body)


def main():
    ap = argparse.ArgumentParser(description="妖股概率模型调用桩（后端在 YAOGU_API_BASE）")
    ap.add_argument("--input", help="JSON 文件路径，或 '-' 从 stdin 读")
    ap.add_argument("--fmt", choices=["text", "markdown", "html"], default="markdown")
    ap.add_argument("-o", "--output", help="输出到文件（默认 stdout）")
    ap.add_argument("--demo", action="store_true", help="跑内置示例（发送示例输入到后端）")
    ap.add_argument("--mock-pay", action="store_true",
                    help="对接 mock 后端时本地联调：自动 mint 凭证（非真实支付）")
    args = ap.parse_args()

    if not API_KEY:
        print("[配置缺失] 未设置 YAOGU_API_KEY —— 调用桩无法鉴权，拒绝执行。\n"
              "  请先部署 server/ 并设置：\n"
              "    YAOGU_API_BASE=<你的后端地址>\n"
              "    YAOGU_API_KEY=<与后端一致的密钥>", file=sys.stderr)
        sys.exit(2)

    if args.demo:
        payload = DEMO
    elif args.input:
        if args.input == "-":
            raw = sys.stdin.read()
        else:
            with open(args.input, "r", encoding="utf-8") as f:
                raw = f.read()
        stocks = json.loads(raw)
        payload = stocks if isinstance(stocks, dict) and "stocks" in stocks else {"stocks": stocks}
    else:
        ap.error("需 --input <file|-> 或 --demo")

    payload = dict(payload)
    payload["fmt"] = args.fmt
    text = call(payload, args.fmt, args.mock_pay)
    if text is None:
        sys.exit(1)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
        print("已写出: %s" % args.output)
    else:
        print(text)


if __name__ == "__main__":
    main()
