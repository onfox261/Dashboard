"""Execute como modulo: python -m tests.integrations.
Os testes sao somente de leitura. Nada muda no sistema.
"""
import argparse
import asyncio
import importlib
import json
import sys
import traceback

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request-notification-access", action="store_true")
    args = parser.parse_args()
    print("Python:", sys.version.split()[0])
    failed = 0
    for name in ("displays", "audio", "music", "bluetooth", "notifications", "hardware", "network"):
        try:
            module = importlib.import_module("modules." + name)
            kwargs = {"request_permission": args.request_notification_access} if name == "notifications" else {}
            result = module.snapshot(**kwargs)
            if asyncio.iscoroutine(result):
                result = asyncio.run(asyncio.wait_for(result, timeout=30))
            print(f"[OK] {name}: {json.dumps(result, ensure_ascii=True)}")
        except Exception as exc:
            failed += 1
            print(f"[PENDENTE] {name}: {type(exc).__name__}: {exc}")
    print("Testes com falhas:", failed)
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(run())
