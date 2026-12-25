# Cross-Platform Validator Notes

# 跨平台验证器的两条状态纪律

_SinoSFT Digital Builder_

A validator that passes on one operating system is not automatically a validator that behaves correctly on another. Platform differences surface most sharply at the boundary between a process that could not be launched and a process that ran but produced no usable evidence.

在一个操作系统上全绿的验证器，并不自动等于在另一个操作系统上行为正确。平台差异最常出现在两类情形的交界处：进程根本无法启动，以及进程确实运行了却没有产出可用证据。

## 1. Separate observation from execution environment

## 一、把观测状态与执行环境状态分开

Do not hard-code an executable extension. Resolve the client by searching the platform path first, and record why a client was unavailable. When no client exists, the observation is indeterminate because no result was produced; the execution environment itself is blocked because the request was never made. Both outcomes must refuse to assert a positive result, but they are not the same fact.

不要硬编码可执行文件扩展名。先按平台路径解析客户端，并如实记录解析失败的原因。客户端缺失时，观测结果不可判定，因为没有产出任何结果；执行环境本身则处于阻塞态，因为请求从未发出。两者都必须拒绝给出肯定结论，但它们不是同一种执行事实。

Keep the two layers distinct in machine-readable output. A single catch-all status hides the difference between "could not run" and "ran but could not decide", and makes cross-platform defects difficult to locate.

在机器可读输出中保留这两层的区分。用一个笼统状态覆盖全部情形，会掩盖「未能运行」与「已运行但无法判定」的差别，也让跨平台缺陷难以定位。

## 2. Derive display labels from the same decision field

## 二、显示标签必须与机器判定同源

A terminal line must not derive its label from a boolean alone. When a result is classified as not attributable, the display must come from the same classification field that feeds the summary. Otherwise the console tells one story while the machine-readable totals tell another, and a reader reasonably concludes that the suite contradicted itself.

终端逐行标签不应只由检出布尔值派生。当某条结果被归为不可归因时，显示必须来自与汇总完全相同的分类字段。否则控制台呈现一种语义、机器统计呈现另一种语义，读者有充分理由认为两者自相矛盾。

Name the count for what it measures. A count of unexpected indeterminate outcomes is not a count of all indeterminate outcomes; some indeterminate outcomes are the expected, correctly detected result of a negative case. Explicit naming keeps reported numbers honest and independently checkable.

计数名称应当准确表达所计对象。非预期不可判定的数量，并不等于全部不可判定结果的数量；有些不可判定结果恰恰是负向用例期望且正确检出的结论。明确的命名让数字保持诚实、可独立核对。

## 3. Hash the bytes actually written

## 三、摘要必须基于实际落盘字节

On systems with text-mode newline conversion, hashing an in-memory string and hashing the file that reaches disk are different operations. Write with explicit encoding, read the file back, compute the digest from those bytes, and compare. Never substitute a decoded-text digest for a disk-byte digest.

在存在文本模式换行转换的系统上，对内存字符串求摘要与对落盘文件求摘要并非同一操作。以显式编码写入、回读文件、基于回读字节计算摘要并逐项比对；不得以解码后文本的摘要替代真实落盘字节的摘要。

## 4. Scope platform claims to the platform actually tested

## 四、平台结论只覆盖实际测过的平台

A controlled stub can verify resolution logic, and an explicit skip can honestly record a gap, but neither is a native run on the target platform. Platform-specific behavior — process-tree cleanup, text newline conversion, on-disk byte semantics — must be exercised natively on that platform before a cross-platform claim is made.

受控桩可以验证解析逻辑，显式跳过也可以如实记录缺口，但两者都不是目标平台上的原生运行。平台专属行为——进程树清理、文本换行转换、落盘字节语义——必须在该平台原生执行过，才能给出跨平台结论。

Report applicable and skipped case counts per platform. A combined index count is not a per-platform measurement when some cases are inapplicable on a given operating system. Independent outside timing should also be used to check wall-clock budgets, distinguishing runner-internal elapsed time from interpreter startup. After an independent reproduction, re-check the static input set and the deliverable identity digest to confirm that the baseline stayed untouched.

应按平台分别报告适用用例数与跳过数。当部分用例在某操作系统上不适用时，跨平台合计计数不能当作该平台的实测结论。时间预算也应由独立外层计时核对，区分运行器内部耗时与解释器启动开销。独立复现结束后，应再次核对静态输入集合与交付物身份摘要，确认基线未被改动。

## Boundary

## 边界

These are general method notes for engineers who build or audit reproducible validators. They describe no project-specific implementation, no private parameter, and no engineering safety claim.

本文面向构建或复核可复现验证器的工程师，仅陈述通用方法。文中不含任何项目专有实现、私有参数或工程安全承诺。
