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

## 5. Keep the raw bytes, not only the decoded text

## 五、保留原始字节，不要只保留解码后的文本

A successful exit code does not prove that the output was captured. When a child process writes bytes in an encoding the parent does not expect, text-mode decoding can fail inside the reader that drains the pipe. The parent then observes a clean exit code while the captured output is empty or truncated. A gate that checks only the exit code will report success over missing evidence.

进程退出码为零，并不能证明输出已经被捕获。当子进程以父进程未预期的编码写出字节时，文本模式解码可能在负责排空管道的读取环节失败。此时父进程看到的是干净的退出码，而捕获到的输出却是空的或被截断的。只检查退出码的门禁，会在证据缺失的情况下报告成功。

Decoding with a replacement policy keeps the pipeline from crashing, but it also converts undecodable bytes into a display form that no longer states how many bytes were actually received. Keep two layers: the raw bytes as the integrity basis, and the decoded text as a reading aid. A replacement character is evidence that something was lost, not evidence that the output is complete.

用「替换」策略解码可以避免管道崩溃，但它同时把无法解码的字节转换成一种显示形态，无法再说明实际收到了多少字节。应当保留两层：原始字节作为完整性依据，解码文本作为阅读辅助。替换字符是「有东西丢失了」的证据，而不是「输出是完整的」的证据。

Test the capture layer against a child that deliberately emits bytes the declared encoding cannot represent. Verify both that the original bytes survive intact and that the decoded view remains readable. When a test asserts only that a replacement character appeared, it establishes that decoding did not crash — it does not establish that the output survived.

应当用「故意输出声明编码无法表示的字节」的子进程来检验捕获层，同时验证两件事：原始字节完整保留，解码视图仍可阅读。若一项测试只断言出现了替换字符，它证明的是解码没有崩溃，并没有证明输出存活。

## 6. Treat in-package agreement as consistency, not as external truth

## 六、把包内一致当作一致性，而不是外部真实性

A package can carry its own expected digests, its own file list, and the source code that checks one against the other. When all three are maintained by the same party, agreement among them proves internal consistency only. An actor able to modify the whole package can recompute all three so that they agree with each other while describing something entirely different from what was independently approved.

一个包可以自带期望摘要、自带文件清单，以及校验二者的源码。当三者由同一方维护时，它们彼此一致只证明内部一致性。能够改动整个包的一方，可以重算三者使其彼此吻合，而内容已与独立批准过的东西完全不同。

For that reason, the approval that carries weight should live outside the package, be obtained through a different channel, and be held by someone other than the publisher. A reviewer can help check signatures and evidence chains, but a check performed by the same party that produced the artifact should not be presented as an independent guarantee.

因此，具备效力的批准应当位于包之外、经由另一条渠道取得，并由发布方之外的独立方留存。复核者可以协助检查签名与证据链，但由产出方自行完成的检查不应被当作独立保证。

Keep the two roles separate in wording as well. In-package digests are consistency checks; external approval is authenticity. Report them under those names, and state plainly which one a given verification covered.

表述上同样要分清两种角色。包内摘要属于一致性检查，外部批准才涉及真实性。应当按这两种名义分别报告，并明确说明某一次验证究竟覆盖了哪一层。

## 7. Exercise absence and timeout against a real environment

## 七、把「缺失」与「超时」放到真实环境里检验

Some failures can only be located by letting them happen. A missing external client and a client that was started but never answers look identical to a test that never really starts the client: both produce no result. A timeout supplied by the test harness proves only that the harness can measure time.

有些故障只有让它真的发生才能定位。外部客户端缺失，与客户端已启动但始终不应答，在「从未真正启动客户端」的测试里长得一模一样：都没有产出结果。由测试装置提供的超时，只能证明装置会测时间。

Construct the situation with the code under test left untouched. Point the executable search path of a real child process at a directory that does not hold the target executable, rebuild the remaining environment from the platform's minimum set, and let that child run for real. The same construction with a path that does hold the executable must then resolve normally.

做法是：在不改动被测代码的前提下把情形造出来。把真实子进程的可执行搜索路径指向一个不含目标可执行文件的目录，其余环境变量按平台最小集重建，让这个子进程真实运行。同样构造下，若路径改为确实含有该可执行文件的目录，解析就必须正常成功。

That second run gives the absence case an independent reading. When the missing-path run and the present-path run yield the same observable result, the criterion is not measuring absence at all — it is measuring nothing. An assertion that cannot fail is not evidence, whatever shape it takes.

第二重运行让「缺失」情形有了独立读数。如果「缺失路径」与「存在路径」两次运行给出同样的可观测结果，那么该判据根本没有在测量缺失——它什么都没测量。一个不可能失败的断言不是证据，无论它长什么样。

A timeout deserves the same treatment. Start a real executable that genuinely hangs, wait for the real deadline to pass, and check that the elapsed time actually covered the window. Report that outcome as a timeout, and keep it apart from the case where the available evidence is insufficient to decide. Those are different facts and must not be folded into one.

超时也应同等对待。启动一个真实挂起的可执行程序，等真实的截止时间过去，并核对实际耗时确实覆盖了该窗口。结果应如实报告为超时，并与「现有证据不足以判定」的情形分开。这两件事是不同的事实，不能折叠成一个。

Cleaning up afterwards needs evidence that the process is gone. Prefer a signal that does not depend on enumerating processes, because enumeration differs across platforms, and a criterion that silently finds nothing looks exactly like a criterion that had nothing to find. One such signal is a heartbeat file the child keeps appending to: past the deadline, that file must stop growing.

事后清理需要有「进程确实已经不在了」的证据。应当优先选用不依赖进程枚举的信号，因为进程枚举在各平台表现不同，而一个静默地什么都没找到的判据，与「确实没有东西需要清理」的判据看起来一模一样。一种这样的信号是子进程持续追加写入的心跳文件：过了截止时间后，该文件必须停止增长。

Then let the criterion prove itself. Take the same measurement in a situation where the process is still alive. The heartbeat must still be growing there. If it also stands still in that situation, the criterion is constant, and a constant criterion cannot certify that anything was terminated.

判据必须能自证。在进程仍然存活的情形下，用同一把尺子再量一次：此时心跳必须仍在增长。若在那种情形下它同样不再增长，该判据是恒真的；恒真的判据无法证明任何东西被终止过。

Finally, settle timeouts per source. When one source stops answering, record that source as unanswered and let every other source be judged on its own evidence. A single global switch would let one stalled source decide the outcome of all the others, and the resulting report would describe a system-wide condition that never existed.

最后，超时必须按来源独立结算。某一个来源停止应答时，只把该来源记为未应答，其余来源各自按自己的证据评判。一个全局开关会让一个卡住的来源替所有来源做决定，报告随之描述一种从未发生过的系统性状况。

The general principle behind all of it: every criterion that claims something did or did not happen should be able to say how it would fail in the opposite case. A criterion that cannot is decoration.

由此得出一条通则：每一条声称「发生了」或「没有发生」的判据，都应当能说清自己在相反情形下会如何失败。说不清的判据只是装饰。

## Boundary

## 边界

These are general method notes for engineers who build or audit reproducible validators. They describe no project-specific implementation, no private parameter, and no engineering safety claim.

本文面向构建或复核可复现验证器的工程师，仅陈述通用方法。文中不含任何项目专有实现、私有参数或工程安全承诺。
