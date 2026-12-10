# 设备扫码系统

南路科技设备巡检表的手机填写界面预览。

## 访问地址

https://nanlutech.github.io/qr-device-system/

打开即可看到全部巡检表，点任意一张进入手机端填写界面。

## 站点结构

```
index.html              列表页
demos/
  d6/index.html         消防水泵房日检记录表
  d7/index.html         生活水泵房日检记录表
  d10/index.html        二次加压生活水泵房日常巡查记录表
  d11/index.html        1号高配房/配电房日检记录表
  d12/index.html        2号高配房/配电房日检记录表
```

## 更新网站

页面由脚本生成，不要手改 `index.html` 和 `demos/`。

```powershell
python build-site.py     # 从 草料/ 读预览，重新生成页面
git add -A
git commit -m "docs: 更新示例预览"
git push
```

推送后约 1 分钟 GitHub Pages 自动生效。

加新表：在 `build-site.py` 的 `TABLES` 里加一项（目录名、表名），重跑即可。

## 说明

- 页面为**示意预览**，照着真实填写界面做的模拟，不能提交数据。
- `草料/` 目录是本地产出，含内部沟通记录，已排除在版本库之外。

---

© 南路科技 NanluTech
