# 快速参考：用户提示词示例

## 🎯 大女主类型（重点推荐）

```bash
# 手撕渣男型
python main.py --prompt "大女主,手撕渣男,和平离婚,无金手指,智慧勇气"

# 整顿夫家型
python main.py --prompt "大女主,整顿夫家,摆平婆媳妯娌,不靠男人靠智慧"

# 职场女强人
python main.py --prompt "大女主,职场女强人,打败性别歧视,无CP,事业有成"

# 二婚逆袭
python main.py --prompt "大女主,二婚逆袭,创业成功,前夫后悔,经济独立"

# 女性觉醒
python main.py --prompt "大女主,女性觉醒,从依附到独立,成为行业翘楚"
```

## 💔 追妻火葬场

```bash
python main.py --prompt "追妻火葬场,男主虐女主,女主心死离开,男主发疯找她"
```

## 👑 团宠

```bash
python main.py --prompt "全家团宠,7个哥哥宠女主,谁欺负她全家出动"
```

## 🔄 重生/穿越

```bash
python main.py --prompt "重生复�vent,前世被害,重生后复仇,一个个收拾仇人"

python main.py --prompt "穿书炮灰,改命逆袭,走上人生巅峰"
```

## 🎭 真假千金

```bash
python main.py --prompt "真假千金,真千金不受宠,假千金绿茶,最后大反转打脸"
```

## ⚔️ 组合示例

```bash
# 大女主 + 医术传承
python main.py --prompt "大女主,医术传承,和平离婚,成为神医,前夫后悔"

# 大女主 + 穿越
python main.py --prompt "穿越,大女主,商业奇才,不依附男性,从贫穷到富甲天下"

# 重生 + 大女主 + 职场
python main.py --prompt "重生,大女主,职场精英,手撕前夫和小三,事业爱情双丰收"
```

## 🔧 常用参数组合

```bash
# 生成 6 章
python main.py --chapters 6 --prompt "大女主,手撕渣男"

# 仅文本不生成语音
python main.py --prompt "大女主,职场女强人" --text-only

# 自动审批
python main.py --prompt "大女主,整顿夫家" --auto-approve

# 全套组合
python main.py --chapters 6 --prompt "大女主,和平离婚,事业成功" --tts siliconflow --auto-approve
```

## 💡 提示词技巧

1. **越具体越好** - "大女主,手撕渣男,整顿夫家,无金手指" 比 "大女主" 更精确
2. **用逗号分隔** - 让AI理解各个要素
3. **参考 01_concept.txt** - 查看所有可用的类型和元素
4. **无CP选项** - 如果不想要感情线，加上 "无CP"

## 📝 不满意？

如果生成的内容不满意：
1. 审批时选择 `n` 重新生成
2. 调整提示词，使其更具体
3. 查看 `README_USER_PROMPT.md` 了解更多技巧
