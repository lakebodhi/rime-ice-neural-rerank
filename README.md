# 雾凇拼音神经重排扩展

给 [雾凇拼音](https://github.com/iDvel/rime-ice) 加一层本地神经重排。Rime 仍负责把拼音解码成候选，这个扩展只在整句候选之间再挑一次更通顺的首选。

它不是新的输入法，也不替换雾凇词库。可以把它看成雾凇的一个可选更新包。

## 它做什么

雾凇原来的整句排序主要靠词库和语法模型。这个扩展在后面加了一个很小的字级神经网络：

1. Rime 先给出候选
2. 如果首选是整句，并且还有其他等长整句
3. 本机服务给这些整句打分
4. 只有新首选明显更好时，才把它提到第一位

词库已经精确命中的短词不会被改掉。服务没开、超时或出错时，输入法保持原来的顺序。

当前模型只做推理，不会根据你的打字记录自动训练。Rime 自己的用户词库仍然会照常学习。

## 环境要求

- 已安装 Rime，并启用雾凇拼音 `rime_ice`
- Rime 需要 Lua 插件，雾凇本身就依赖它
- `python3`、`numpy`、`curl`
- Linux 上常见目录会自动探测：
  - ibus: `~/.config/ibus/rime`
  - fcitx5: `~/.local/share/fcitx5/rime`

macOS 鼠须管、Windows 小狼毫也可以手动复制文件，但本仓库的安装脚本目前按 Linux 路径编写。

## 安装

```bash
git clone https://github.com/lakebodhi/rime-ice-neural-rerank.git
cd rime-ice-neural-rerank
python3 -m pip install --user -r requirements.txt
bash scripts/install.sh
```

如果自动探测不到用户目录：

```bash
RIME_USER_DIR="$HOME/.config/ibus/rime" bash scripts/install.sh
```

安装脚本会做这些事：

- 把服务安装到 `~/.local/share/rime-ice-neural-rerank`
- 把 `lua/neural_rerank.lua` 复制到 Rime 用户目录
- 在 `rime_ice.custom.yaml` 里追加滤镜，并把 `translator/max_sentences` 设为 5
- 启动本机服务 `http://127.0.0.1:18765`

然后重新部署 Rime，例如：

```bash
ibus restart
```

## 验证

```bash
curl -s http://127.0.0.1:18765/health
```

应返回 `{"ok":true}`。

然后输入：

- `zheshiyigehaozhuyi`：首选应更容易出现「这是一个好主意」
- `jintiantianqihenhao`：首选仍应是「今天天气很好」
- `shiyan`：短词仍走原来的词库排序，例如「实验」

## 手动启用

如果不想跑安装脚本，可以自己做这三步。

1. 启动服务：

```bash
python3 python/server.py
```

2. 把 `lua/neural_rerank.lua` 复制到 Rime 用户目录的 `lua/` 下。

3. 在 `rime_ice.custom.yaml` 中加入：

```yaml
patch:
  translator/max_sentences: 5
  engine/filters/+:
    - lua_filter@*neural_rerank
```

`max_sentences` 需要大于 1，否则引擎通常只造一句，模型没有可比较的整句候选。这项设置需要 librime 1.17 或更新版本。

## 启动和停止服务

```bash
bash ~/.local/share/rime-ice-neural-rerank/scripts/start.sh
bash ~/.local/share/rime-ice-neural-rerank/scripts/stop.sh
```

服务只监听本机 `127.0.0.1`。

## 卸载

```bash
bash scripts/uninstall.sh
```

然后重新部署 Rime。

## 限制

- 它只能重排已经出现的候选。正确写法如果根本没被解码出来，模型补不出来。
- 它不训练，也不会上传你的输入内容。
- 每次整句重排会多几十毫秒。服务不可用时会自动跳过。
- 它依赖雾凇已经开启整句输入。

## 模型

仓库附带 `models/sentence-model.safetensors`，来自 [chinese-ime-lm](https://github.com/metasequoiaime/chinese-ime-lm) 的 4.25M 字级重排模型，约 4.5 MB。

校验值：

```text
sha256  86ac529510cb3b4968a5e6ade83ec8080f5b34a0a681e75c362accbbd387d1c1
```

模型许可见 [NOTICE](NOTICE)。

## 许可

本仓库代码使用 Apache-2.0。雾凇拼音本身仍遵循其原项目许可。
