# 设备扫码系统

南路科技设备巡检二维码的示例预览站点。

## 访问地址

https://nanlutech.github.io/qr-device-system/

打开即可看到全部巡检表，点任意一张进入：手机端填写界面 + 现场打印标签。

## 站点结构

```
index.html              总览页，列出全部表格
demos/
  d6/index.html         消防水泵房日检记录表
  d6/label.png
  d7/index.html         生活水泵房日检记录表
  d7/label.png
  d10/index.html        二次加压生活水泵房日常巡查记录表
  d10/label.png
```

## 更新网站

页面由脚本生成，不要手改 `index.html` 和 `demos/`。

```powershell
python build-site.py     # 从 草料/ 读预览与标签图，重新生成页面
git add -A
git commit -m "docs: 更新示例预览"
git push
```

推送后约 1 分钟 GitHub Pages 自动生效。

加新表：在 `build-site.py` 的 `TABLES` 里加一项（编号、目录名、表名、频率、简介、短链），重跑即可。

## 说明

- 页面为**示意预览**，手机上照着真实填写界面做的模拟，不能提交数据。
- 标签图下方的扫码地址是真实短链，扫码进的是草料线上表单。
- `草料/` 目录是本地产出，含内部沟通记录，已排除在版本库之外。

---

© 南路科技 NanluTech
