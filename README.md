# distill-skill

Turn source material into an installable agent skill — or find out it isn't worth one.

Feed it a book, a manual, a paper, a product brochure, a spec sheet, a table, a
one-page flyer, even a skill someone else already wrote. It reads the material,
keeps only what would actually change a model's behaviour, and writes a single
`SKILL.md` you can install in Claude Code, the Claude desktop app, or any agent
framework that loads skills.

It is equally willing to tell you the material yielded nothing.

**[English](#english)** · **[中文](#中文)**

---

## English

### The one idea

A summary answers *what does this material say*. A skill answers *when I hit
situation X, what do I do differently than I would have*. Only the second is
worth installing.

So every candidate line has to survive three questions — the **delta test**:

1. Would a strong model that never read this material do this anyway? → cut
2. Does it change the output of a specific decision? Can't name the change? → cut
3. Strip the qualifiers. Is what's left just domain-agnostic common sense? → cut

What survives is usually not the material's headline ideas. It's the thresholds,
the counterintuitive exceptions, the failure modes, the ordering constraints
that can't be reversed, and the verbatim phrasings a model can't generate on its
own.

### Refusing is a supported outcome

Tiering is decided by **how many units survive the delta test**, never by page
count. A 600-page book that yields four rules gets a four-rule skill.

| Surviving units | Tier | Output |
|---|---|---|
| 0–2 | NO-SKILL | No skill. A one-page fact card plus why it isn't worth one |
| 3–9 | MICRO | One `SKILL.md`, body under 80 lines |
| 10+ with structure | FULL | One `SKILL.md`, body ≤6000 tokens |

Most flyers land in NO-SKILL or MICRO. That's the honest answer, and it's the
reason this isn't a summarizer with extra steps. See
[`examples/slogan-flyer/`](examples/slogan-flyer/) for a refusal in full.

### Install

Pick **one** of the two — they're the same skill, and installing both just makes
your router choose between duplicates.

- `skills/distill-skill/` — English body
- `skills/distill-skill-zh/` — Chinese body

**Claude Code.** Copy the directory to `~/.claude/skills/` for all projects, or
to `.claude/skills/` in a project root for just that one.

```bash
git clone https://github.com/mococouo/distill-skill.git
cp -r distill-skill/skills/distill-skill ~/.claude/skills/
```

**Claude desktop app.** Zip the directory with a `.skill` extension, from the
*parent* directory so the folder is the top level, then hand the file to Claude
and press Save skill.

```bash
cd skills && zip -r distill-skill.skill distill-skill/
```

Unzipping must give you `distill-skill/SKILL.md`, not a bare `SKILL.md`. A bare
one won't install.

**Any other agent framework.** There's no shared convention, but two wirings
cover most of them. Either concatenate the body into the system prompt and use
`description` to decide whether to load it, or index `description` in a vector
store and inject the body on a hit. Past a handful of skills the second is the
only one that scales — system prompts don't.

Restart the host afterward; most only scan for skills at startup.

### Using it

Once installed, just say what you want:

> Read this manual and make a skill out of it.
> 把这本书提炼成一个 skill。
> Is this brochure worth turning into a skill?

The skill drives the rest: it checks that the document arrived intact, picks an
extraction mode, reads in batches while recording units with source anchors,
runs the delta test, assigns a tier, and then puts the result through a
self-audit, a red-team, and a machine check before handing it to you.

**Recognition is the host's job, not this skill's.** By the time material
reaches the model, the host has already turned the file into text. This skill
starts from that text — it does not re-run OCR or re-parse formats. What it does
do is check the text for truncation and for flattened tables, and ask you for
the missing pages instead of quietly filling the gap from its own knowledge.
For a scan the host couldn't read, use whatever recognition you have locally;
that choice is yours, and deliberately outside the skill's scope.

### Checking what comes out

```bash
python3 tools/validate_skill.py path/to/my-skill
python3 tools/validate_skill.py path/to/my-skill --strict   # warnings fail too
python3 tools/validate_skill.py --self-test                 # check the checker
```

Standard library only, Python 3.8+. It catches structural faults and filler
density in both English and Chinese: a `description` too vague to ever route, a
body that reads like a knowledge summary because almost no bullet carries a
trigger condition, leftover `TODO` markers, machine-local paths that break on
another computer, non-portable frontmatter fields.

It deliberately does **not** flag lowercase redactions like `0571-8888xxxx` —
those are facts from the source, and a checker that cries wolf on real data is
one authors learn to ignore. It also strips fenced code before looking for
filler, so an example script that *names* a banned phrase isn't accused of using
one. Both behaviours are pinned by the self-test.

What it cannot check is whether the content is any good. That's what the
self-audit and red-team in `SKILL.md` are for. Both gates have to pass.

### What's actually been tested

Worth stating plainly, since it bounds what you should trust:

- The MICRO path is verified end to end. A one-page gym flyer produced a
  12-unit, ~680-token skill; a slogan-only flyer correctly produced no skill.
  Both are in [`examples/`](examples/).
- **The FULL path has never been run on a genuinely long book.** The tiering
  rules and batching guidance are reasoned, not measured. If you run it on 600
  pages, I'd like to hear what broke.
- Both skill bodies pass `tools/validate_skill.py` with zero errors and zero
  warnings, and each sits under the 6000-token budget it imposes on its own
  output.
- The install instructions are verified for Claude Code and the Claude desktop
  app. The advice for other frameworks is general architecture, not a tested
  claim about any specific product.
- The thresholds are calibrated smell tests, not derived constants — 3 units for
  MICRO, 15% condition-carrying bullets, 6000 tokens. Treat them as defaults
  worth arguing with.

### Copyright

Rules, thresholds, and methods are facts and procedures; distilling them is
ordinarily fine. Wholesale text is a different matter. Don't ship a skill that
carries a book's full text or long passages, keep verbatim quotes to the
sentence level, and name the source. `SKILL.md` says the same thing where it
matters.

### Contributing

Useful contributions, roughly in order of value: a FULL-tier run on a real book
with notes on what broke, extraction-mode guidance for material types the table
handles badly, additional self-test cases for false positives you hit, and
install wirings verified on hosts I couldn't test.

Run `python3 tools/validate_skill.py --self-test` before opening a PR. If you
change a skill body, validate it and say what the token count moved to.

### License

MIT. See [LICENSE](LICENSE).

---

## 中文

### 唯一的核心想法

摘要回答"这份材料讲了什么"，skill 回答"我遇到 X 的时候该怎么做，而这跟我原来
的做法不同"。只有后者值得装进模型。

所以每条候选内容都要过 **delta 测试**，三问全过才留：一个没读过这份材料的强模
型会不会自然而然就这么做（会就删）；它能不能改变某个具体决策的输出（说不出改
变了什么就删）；去掉修饰后剩下的是不是一句放到任何领域都对的通识（是就删）。

活下来的往往不是材料的大标题观点，而是具体阈值、反直觉的例外、失败模式、不能
颠倒的决策顺序，以及模型自己生成不出来的原话措辞。

### 提炼不出来是正常结果

定档看的是**过了 delta 测试的存活单元数**，跟原材料页数无关。六百页的书只活下
来四条，就做四条的 skill。

| 存活单元 | 档位 | 产出 |
|---|---|---|
| 0–2 | NO-SKILL | 不做 skill，给一页事实卡并说明为什么不值得 |
| 3–9 | MICRO | 单个 `SKILL.md`，正文 80 行以内 |
| ≥10 且有层次 | FULL | 单个 `SKILL.md`，正文 ≤6000 tokens |

宣传单绝大多数落在前两档。这是诚实的答案，也是它跟"套壳摘要器"的区别所在。
完整的拒绝案例见 [`examples/slogan-flyer/`](examples/slogan-flyer/)。

### 安装

两个版本**只装一个**，同时装只会让路由在重复项之间犹豫。

- `skills/distill-skill-zh/` — 中文正文
- `skills/distill-skill/` — 英文正文

**Claude Code**：拷进 `~/.claude/skills/` 全局可用，或拷进项目根的
`.claude/skills/` 只对该项目生效。

```bash
cp -r distill-skill/skills/distill-skill-zh ~/.claude/skills/
```

**Claude 桌面端**：在**父目录**打包成 `.skill`（就是改后缀的 zip），交给 Claude
点 Save skill。解压出来必须是 `distill-skill-zh/SKILL.md`，散落的 `SKILL.md`
装不上。

```bash
cd skills && zip -r distill-skill-zh.skill distill-skill-zh/
```

**其他 agent 框架**：没有统一约定，常见两种接法——正文拼进 system prompt、用
`description` 判断要不要加载；或者把 `description` 灌进向量库、命中后注入正文。
skill 数量一多只有第二种撑得住。装完重启宿主，多数宿主只在启动时扫描。

### 怎么用

装好之后直接说：

> 把这本手册提炼成一个 skill
> 这份宣传册值不值得做成 skill
> 从这份资料生成 skill

剩下的由 skill 自己推：验收文档是否完整、定抽取模式、分批精读并带锚点记单元、
过 delta 定档，最后过自审、红队、机器校验三道闸门才交付。

**识别归宿主，不归这个 skill。** 用户把文件交给宿主时，到模型手上通常已经是文
本，所以它不重做 OCR、不重做格式转换，而是从这份文本起步。它要做的是检查文本
有没有被截断、表格有没有被压平，缺了就回头问你——而不是拿自己的领域知识把缺口
补圆。宿主读不了的扫描件，用你机器上现有的识别手段，这一步是你的选择，也是故
意留在 skill 职责范围之外的。

### 校验产出

```bash
python3 tools/validate_skill.py 路径/my-skill
python3 tools/validate_skill.py 路径/my-skill --strict   # 警告也算不通过
python3 tools/validate_skill.py --self-test              # 先查校验器本身
```

只依赖标准库，Python 3.8+。中英双语检查形式硬伤和空话密度：`description` 抽象
到永远不会被路由命中、正文条目几乎没有触发条件（那是知识摘要不是可执行规则）、
残留 `TODO`、换机器就断的本机路径、跨宿主不通用的 frontmatter 字段。

它故意不报 `0571-8888xxxx` 这类小写打码——那是原材料里的真实事实，一个对真实数
据狼来了的校验器，作者会学会绕开它。它也会先剥掉围栏代码块再查空话，这样"示例
脚本里提到某个禁用词"不会被当成"犯了这个词"。两条行为都由 self-test 钉住。

它查不了内容好不好，那是 `SKILL.md` 里自审清单和红队测试的活。两道都得过。

### 哪些跑过，哪些没跑过

说清楚，这决定你该信到什么程度：

- MICRO 路径端到端验证过。一页健身房宣传单产出 12 条单元、约 680 tokens 的 skill；
  一张只有口号的单页正确地没有产出 skill。两个都在 [`examples/`](examples/)。
- **FULL 路径从没在真正几百页的书上跑过。** 定档规则和分批策略是推理出来的，不
  是测出来的。你要是拿六百页跑了，欢迎告诉我哪里崩了。
- 两个 skill 正文都过 `tools/validate_skill.py`，零 ERROR 零 WARN，且都在它对
  自己产出规定的 6000 token 预算内。
- 安装说明在 Claude Code 和 Claude 桌面端验证过。其他框架那段是通用架构建议，
  不是对某个具体产品的实测结论。
- 那些阈值是校准过的嗅探线，不是推导出来的常数——MICRO 3 条、条件词 15%、6000
  tokens。当成可以争论的默认值。

### 版权

规则、阈值、方法属于事实与方法，提炼它们通常没问题；整段原文是另一回事。别让
产出的 skill 夹带全文或成段摘录，原话引文控制在单句级别并注明出处。`SKILL.md`
里在该提的地方也写了同一件事。

### 参与

按价值排序：拿真书跑一次 FULL 档并记下哪里崩了；补充材料类型表处理得不好的抽
取模式；你踩到的误报所对应的 self-test 用例；我没条件测的宿主的安装接法。

提 PR 前先跑 `python3 tools/validate_skill.py --self-test`。改了 skill 正文的，
校验一遍并说明 token 数变成了多少。

### 许可

MIT，见 [LICENSE](LICENSE)。
