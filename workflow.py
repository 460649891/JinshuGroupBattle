import os
import json

async def run(scope):
    base_dir = "d:/20-Games/Library/JSHYL_v5.60C/JinshuGroupBattle/v2_chapters"
    inst_file = "d:/20-Games/Library/JSHYL_v5.60C/JinshuGroupBattle/chapter_instructions.json"
    
    with open(inst_file, "r", encoding="utf-8-sig") as f:
        instructions = json.load(f)

    async def process_chapter(ch):
        file_path = os.path.join(base_dir, f"ch{ch}.md")
        if not os.path.exists(file_path):
            return f"ch{ch}.md not found"
        
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        specific = instructions.get(str(ch), "")
        
        if ch in [384, 388, 391, 397]:
            prompt = f'''浣犳槸銆婄绉樺鑻忋€嬬幇瀹炲寲鏀瑰啓椤圭洰鐨勬牳蹇冪簿淇富绗斻€傜{ch}绔犲瓧鏁板凡闈炲父楗辨弧锛屽洜姝ゆ湰杞彧鍋氥€愬井璋冪簿淇笌鎷嗘銆戯紝缁濅笉鍒犲噺浠讳綍鍓ф儏缁嗚妭鎴栧績鐞嗘弿鍐欍€?銆愮‖鎬х孩绾夸笌鐩爣銆戯細
1. 淇濇寔鍘熸枃瀛楁暟涓嶅彉锛堟垨寰锛夛紝缁濆涓嶈兘鍒犲噺鍐呭銆?2. 姝ｅ父鍙欎簨娈佃惤淇濇寔鍦?45鈥?5 瀛?娈碉紙鍗曠珷骞冲潎娈甸暱涓ユ牸鎺у埗鍦?48鈥?0 瀛?娈碉級锛屾秷闄ゆ墍鏈?>160 瀛楃殑澶х爾澶存銆傚彧鍦ㄥ叧閿紓鍙樸€佸弽杞垨閲戝彞澶勭敤鐭彞鐙珛鎴愭锛屽垏蹇屾媶鎴愭瘡鍙ヨ瘽涓€琛岀殑鈥滅琛岃瘲浣撯€濄€?3. 鍏ㄦ Over34 = 0锛堜换鎰忎袱涓腑鏂囨爣鐐归棿鐨勫垎鍙ヤ弗鏍?鈮?34 瀛楋級銆?4. 閲嶆嫵娓呮礂 AI 鎯婃倸鍙ｇ櫀锛氬交搴曟秷鐏€滃交搴曗€濄€佲€滅灛闂粹€濄€佲€滈鐒垛€濄€佲€滄绉?闆剁偣涓€绉掆€濄€佲€滄瀬鍏垛€濄€佲€滐紒锛佲€濈瓑寤変环璇嶆眹锛屾敼鐢ㄥ厠鍒剁殑鐧芥弿鍒堕€犵湡瀹炵獟鎭劅锛?5. 蹇呴』淇濈暀鍘熸爣棰樻牸寮忥紙濡?## 绗笁鐧綳X绔?鏍囬锛夊拰鏈熬鐨?---銆?6. 涓嶈鍦ㄦ鏂囦腑鍔犲叆涓庡墽鎯呮棤鍏崇殑鍥炲鎴栨敞閲婏紝鐩存帴杈撳嚭淇敼鍚庣殑绔犺妭姝ｆ枃锛?
銆愭湰绔犱笓灞炴牳蹇冧慨鏀硅姹傘€戯細
{specific}

銆愬師鏂囧唴瀹广€戯細
{content}
'''
        else:
            prompt = f'''浣犳槸銆婄绉樺鑻忋€嬬幇瀹炲寲鏀瑰啓椤圭洰鐨勬牳蹇冪簿淇富绗斻€傝鍏ㄩ潰绮句慨涓庡ぇ骞呯簿鎵╀互涓嬬{ch}绔犵殑鍐呭銆?銆愮‖鎬х孩绾夸笌鐩爣銆戯細
1. 瀛楁暟蹇呴』杈惧埌 4850鈥?400 瀛楋紙缁濆涓嶈兘浣庝簬 4400 瀛楋紝绾墿鍐欐瘮闇€鏋侀珮锛夈€傝閫氳繃鏋佸害缁嗚吇鐨勫満鏅櫧鎻忋€佺墿鐞嗗０鍝嶃€佸喎鐑Е鎰熴€佸井鍔ㄤ綔銆佸績鐞嗘帹婕斾笌澶氬洖鍚堝璇濊繘琛屾墿鍐欙紝缁濅笉娉ㄦ按銆佺粷涓嶈刀宸ワ紒
2. 姝ｅ父鍙欎簨娈佃惤淇濇寔鍦?45鈥?5 瀛?娈碉紙鍗曠珷骞冲潎娈甸暱涓ユ牸鎺у埗鍦?48鈥?0 瀛?娈碉級锛屾秷闄ゆ墍鏈?>160 瀛楃殑澶х爾澶存銆傚彧鍦ㄥ叧閿紓鍙樸€佸弽杞垨閲戝彞澶勭敤鐭彞鐙珛鎴愭锛屽垏蹇屾媶鎴愭瘡鍙ヨ瘽涓€琛岀殑鈥滅琛岃瘲浣撯€濄€?3. 鍏ㄦ Over34 = 0锛堜换鎰忎袱涓腑鏂囨爣鐐归棿鐨勫垎鍙ヤ弗鏍?鈮?34 瀛楋級銆?4. 閲嶆嫵娓呮礂 AI 鎯婃倸鍙ｇ櫀锛氬交搴曟秷鐏€滃交搴曗€濄€佲€滅灛闂粹€濄€佲€滈鐒垛€濄€佲€滄绉?闆剁偣涓€绉掆€濄€佲€滄瀬鍏垛€濄€佲€滐紒锛佲€濈瓑寤変环璇嶆眹锛屾敼鐢ㄥ厠鍒剁殑鐧芥弿鍒堕€犵湡瀹炵獟鎭劅锛?5. 蹇呴』淇濈暀鍘熸爣棰樻牸寮忥紙濡?## 绗笁鐧綳X绔?鏍囬锛夊拰鏈熬鐨?---銆?6. 涓嶈鍦ㄦ鏂囦腑鍔犲叆涓庡墽鎯呮棤鍏崇殑鍥炲鎴栨敞閲婏紝鐩存帴杈撳嚭淇敼鍚庣殑绔犺妭姝ｆ枃锛?
銆愭湰绔犱笓灞炴牳蹇冧慨鏀硅姹傦紙蹇呴』瀹屽叏钀藉疄锛夈€戯細
{specific}

銆愬師鏂囧唴瀹广€戯細
{content}
'''
        # Create an agent for this chapter
        a = agent(
            prompt,
            schema={"type": "string"},
            model="inherit",
            role=f"Rewrite Ch{ch}"
        )
        
        try:
            result = await a
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(result)
            return f"Ch{ch} finished: {len(result)} chars"
        except Exception as e:
            return f"Ch{ch} failed: {str(e)}"

    chapters = list(range(379, 407))
    
    batch_size = 5
    results = []
    for i in range(0, len(chapters), batch_size):
        batch = chapters[i:i+batch_size]
        batch_results = await parallel(batch, process_chapter)
        results.extend(batch_results)
        for r in batch_results:
            log(r)
            
    return results

await with_budget(run, max_tokens=10000000, max_seconds=3600)