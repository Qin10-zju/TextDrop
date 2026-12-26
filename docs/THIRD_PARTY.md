# TextDrop Compose · Third-party software

TextDrop Compose uses the unmodified shared libraries Qt 6.11.1, PySide6 6.11.1 and Shiboken6 6.11.1 from the Qt for Python wheels, under the GNU Lesser General Public License version 3. Copyright belongs to The Qt Company Ltd. and contributors. These libraries are supplied separately in the portable distribution. See the accompanying LGPL-3.0.txt and GPL-3.0.txt. Other notices in the distribution belong to their respective projects.

Corresponding upstream source for this build is available at no charge.

- [Qt 6.11.1 source archive](https://download.qt.io/official_releases/qt/6.11/6.11.1/single/qt-everywhere-src-6.11.1.tar.xz)
- [Qt for Python 6.11.1 including PySide6 and Shiboken](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/pyside-setup-everywhere-src-6.11.1.tar.xz)
- [Qt library licensing and third-party components](https://doc.qt.io/qt-6/licenses-used-in-qt.html)
- [Python and Python package sources](https://www.python.org/downloads/source/) and [PyPI](https://pypi.org/)

You may study and modify the libraries, replace them with compatible builds and reverse engineer the combined work for debugging those modifications. To use a compatible build, close TextDrop, keep a copy of the original folder and replace the corresponding DLLs, bindings and plugins under _internal, preserving the layout and architecture. Alternatively install compatible wheels in a fresh build environment and run scripts/build.ps1 from the matching application source. The Windows ZIP includes Python's license and the available notices for dependencies in the build environment.

本版使用未修改的 Qt、PySide6 与 Shiboken6 动态库。相应源码下载地址见上方。你可以研究、修改这些库，并为调试修改而对组合程序进行逆向工程。退出程序并保留原目录副本后，可在 _internal 内按原目录结构替换相同架构的兼容库和插件，或用相应源码包及兼容依赖重新构建。
