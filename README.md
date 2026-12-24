# magnet-115-strm

磁力转存 + 115-STRM 二合一面板，一个容器一个端口。

- **磁力转存**（原 Magnet to Cloud）：搜索磁力、多选批量转存到迅雷网盘或 115 网盘（顶部切换网盘，分别扫码登录）、自动清理小文件、转存后改名
- **115-STRM**（原 115-strm-auto）：面板选择 115 目录树文件，按文件名生成 STRM 指向 AList 直链

面板顶部标签页切换，端口 `7280`。镜像同时发布在 Docker Hub（`czw12599/magnet-115-strm`，飞牛等 NAS 的镜像仓库里可直接搜索）和 GHCR。115-STRM 页可填 AList 地址、用户名、密码，保存时登录换令牌并实测连接（只存令牌不存密码，配置在数据卷 `alist.json`），AList 禁用访客用户时也能用。

## 安装步骤

### 前置准备

- 一台装好 Docker 和 Docker Compose 的机器（NAS、软路由、云服务器都行）
- 115-STRM 功能需要一个已挂载 115 网盘的 [AList](https://alist.nn.ci/)（没有 AList 也能只用磁力转存）
- 磁力转存功能需要迅雷网盘或 115 网盘账号（面板里扫码登录，115 绑定电视端终端，不顶手机端）

### 1. 建目录，放入 compose 文件

```bash
mkdir -p magnet-115-strm/data
cd magnet-115-strm
```

把下面「docker-compose.yml」一节的内容存为 `docker-compose.yml`，并改两个 volume 路径：

- `/path/to/magnet-115-strm/data` → 数据目录（迅雷/115 登录态、转存记录、AList 令牌都在这里，更新时不要动）
- `/path/to/strm` → STRM 输出目录（Emby 等媒体库指向这里）

### 2. 启动

```bash
docker compose up -d
```

浏览器打开 `http://你的NAS-IP:7280`，看到面板即安装成功。

### 3. 首次使用

1. **磁力转存**：切到磁力转存标签页，顶部选迅雷网盘或 115 网盘，扫码登录对应账号，选好目标文件夹即可搜索磁力、批量转存；两个网盘都支持转存后自动清理小文件和主文件改名。
2. **115-STRM**：切到 115-STRM 标签页，在「AList 设置」里填 AList 地址、用户名、密码并保存（只存令牌不存密码）。115 网盘生成 STRM 文件，需要首先在 115 网站的根目录文件夹「显示更多」里选择生成目录树，这样软件就会检测到目录树，然后点击生成即可（目录树文件 `*_目录树.txt` 放在网盘根目录或二级目录；面板里点「⟳ 立即同步」也会自动找到最新的目录树并生成）。
3. **Emby**：媒体库路径指向 STRM 输出目录，扫库即可播放。

### 飞牛 NAS 用户

在飞牛 Docker 的镜像仓库里搜索 `czw12599/magnet-115-strm` 可直接拉取；创建容器时端口映射 `7280:7280`，两个 volume 按上面 compose 填（数据目录和 STRM 输出目录），环境变量照抄即可。

### 更新

```bash
docker pull czw12599/magnet-115-strm:latest
docker compose up -d
```

数据卷不要动，登录态和记录不会丢。面板里也有版本号和「检查更新」按钮。

> 实在不会装的话，让 AI 帮你安装：把这个仓库地址发给你的 AI 助手，让它按上面的步骤帮你装。

## docker-compose.yml

```yaml
services:
  magnet-115-strm:
    # Docker Hub 镜像，飞牛等 NAS 的镜像仓库里可直接搜索
    image: czw12599/magnet-115-strm:latest
    container_name: magnet-115-strm
    restart: unless-stopped
    ports:
      # 面板端口：磁力转存和 115-STRM 都在这个端口，标签页切换
      - "7280:7280"
    environment:
      # 容器内监听端口，与上面映射保持一致
      PORT: "7280"
      # 迅雷扫码登录用无头浏览器，保持 true
      HEADLESS: "true"
      # 115 网盘在 AList 里的挂载路径
      ALIST_MOUNT: "/115网盘"
      # 生成 STRM 时去掉目录树前几层（1=去掉根目录层）
      EXCLUDE_LEVELS: "1"
      # 目录树里已不存在的 STRM 是否自动删除（1=删，0=保留）
      DELETE_ABSENT: "1"
      TZ: "Asia/Shanghai"
    volumes:
      # 迅雷登录态和转存记录，沿用旧项目目录，切换不丢登录
      - /path/to/magnet-115-strm/data:/data
      # STRM 输出目录，Emby 媒体库指向这里
      - /path/to/strm:/strm
```

数据卷沿用旧项目目录：迅雷登录与转存记录在 `/data`，STRM 输出在 `/strm`，从旧容器切换不丢数据。

## 一键拉取 / 更新镜像

```bash
docker pull czw12599/magnet-115-strm:latest
```

拉完删除旧容器，在项目里重新启动即为新版；面板带版本号和「检查更新」按钮。

## 免责声明

- 本项目仅供个人学习与技术研究使用，请勿用于任何商业用途。
- 本项目不提供、不存储、不分发任何影视、音乐等受版权保护的内容；磁力搜索结果来自第三方公开站点，STRM 文件仅为指向用户自有网盘的文本链接。内容的合法性与版权归属由使用者自行判断和负责。
- 使用者应确保其使用行为符合所在国家/地区的法律法规以及迅雷、115、AList 等第三方服务的用户协议。因使用本项目产生的任何纠纷、损失或法律责任，由使用者自行承担，项目作者不承担任何责任。
- 本项目按「现状」提供，不提供任何明示或默示的担保，包括但不限于可用性、稳定性与数据安全。请自行备份重要数据。
- 迅雷、115 网盘等名称与商标归其各自权利人所有，本项目与上述公司无任何关联。
- 如权利人认为本项目侵犯其合法权益，请通过 GitHub Issues 联系，作者将及时处理。
