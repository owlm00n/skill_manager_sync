# Driver-Interface_Calling_Mechanisms

最近在追一个 interface probe 偶发失败的问题，最后发现不是 probe 本身，而是调用链上游提前释放了资源。本文记录定位方法和两个容易踩的坑。

## 问题

设备节点已经生成，`probe()` 也执行了，但用户态打开时偶尔返回 `-ENODEV`。单次复现概率很低，连续跑压力脚本时更容易出现。

## 环境

- Linux 6.6
- 驱动通过 platform bus 注册
- 用户态通过 sysfs 触发 open

## 定位过程

先确认不是时序竞争：

```c
if (!drvdata)
    return -ENODEV;

ret = pm_runtime_get_sync(drvdata->dev);
if (ret < 0)
    return ret;
```

第二个坑是错误路径没有 balance：

| 路径 | 资源状态 | 结果 |
|---|---|---|
| 正常打开 | get + put | 稳定 |
| 超时退出 | 只 get | 引用计数泄漏 |
| 并发关闭 | 重复 put | 过早释放 |

## 结论

这类问题不要只看 `probe()`。调用链上每一个 `get_sync()`、`put()` 和异步回调都要成对检查，尤其是超时和异常分支。
