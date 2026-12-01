# 大秦人物与场景模型

亲征场景从本目录加载将士、工匠、医官、绳索队、马匹、车船和营地模型。人物与马匹的腿分别实例化，由队伍的行进状态驱动。宫殿使用四套朝堂人物。每套保留衣袍、双臂和双足的独立节点，供对话、转身和行走动画使用。六个亲征地区使用连续地形与透视镜头。「观景」可在同一场景中查看地貌，右键环视，滚轮调整距离。

## 商市、草原与粮帐

- 商市两层拱廊由 [拱廊制作脚本](../../tools/art/build_caravan_galleries.py) 生成。券腹、窗台、栏杆与廊后隔墙各有三维体量。驮骆驼的体态、驮架和布袋依据 [侧面设定](../../docs/art/caravan-pack-camel.jpg) 制作，[骆驼制作脚本](../../tools/art/build_caravan_camel.py) 生成模型与贴图。

- 第三章街口的织毯摊与铜器摊分别导入为 `souk_carpet_shop.glb` 和 `souk_coppersmith.glb`。卷毯层、陈列毯、棚面与编筐均有独立网格。制作脚本同时生成羊毛纹样与旋压金属贴图，两个摊位共享木材与棚布材质。[货摊模型制作脚本](../../tools/art/build_souk_stalls.py)

- 商市按项目地区原画扩展成宽幅构图，再按同一主机位制作尖拱门、双层廊道、染坊、铜器摊、驮队与后街。门洞贯穿建筑，左右两条运输路线均可入港。织毯使用生成的茜红、靛蓝与赭金织纹。门楼石雕和地面磨损取自项目主图。[商市设定](../../docs/art/caravanserai.jpg)
- 草原以雪山、片岩、冻河与毡帐组控制远近层次。雪山和近岸岩体各有独立几何，冰纹、带霜土壤和片岩纹理来自一张分区生成的材质图。原生「观景」可以切换日景与雪夜。[草原设定](../../docs/art/steppe-camp.jpg)
- 前营粮帐依据剧情原画搭建。实收簿、粮袋、油灯、木架与人物均有体积，三处调查点跟随物件投影。蒙毅沿用项目年长朝臣的面部，另做了扶案姿势、交领长袍、衣带、双手与下颌短须。榆木、粗麻和帐布取自新生成的材质图。[粮帐原画](../expedition/yumen_granary.jpg)

### 商市铺石与动画来源

- 铺石以[商市原画](../../docs/art/caravanserai.jpg)为参照，通过内置图像生成生成[俯视材质设定](../../docs/art/souk-paving-study.jpg)。[铺石制作脚本](../../tools/art/build_souk_setts.py)修整材质边缘、生成可循环法线。[驼队制作脚本](../../tools/art/build_caravan_camel.py)从本项目侧面设定制作驮具与步态。

```text
Create an original material texture square for the foreground road of this period caravanserai concept. Use the attached concept only as a color, scale and material reference. The output is a perfectly top-down orthographic material scan of exactly one surface, an old bazaar paved with weatherworn irregular, mostly rectangular hand-hewn matte sandstone setts in staggered courses. Each stone approximately 18–32 cm in reality, total tile covers 3 × 3 metres. Shallow narrow sandy joints are visible but not black. Mix cool greige and mild honey limestone with a few subtle umber stones, tiny worn chips and sparse sand polish. Natural grade and quiet micro detail, finely detailed realistic historical game art. The stone pattern should tile in both directions with matching edge courses. Diffuse neutral illumination, albedo-only, no visible cast shadows or highlights, no ambient occlusion, no perspective, no people, palms or objects, no lettering or layout border.
```

## 人物美术来源

- 远征武将取形于项目图鉴的霍去病立绘。以该图生成正面中性人脸、黑青铜胸甲、肩甲浮雕和暗纹绢料四块材质，再分别展开到脸、弧形甲片与布面上。[霍去病](../portraits/huoqubing.jpg)
- 朝堂以本项目三幅叙事画为参考。生成时分别要求壮年帝王、年长大臣、年轻军官的正面脸，以及黑底金线的龙纹织物。冕板、垂旒、发髻、朝服和衣襟通过三维几何成形。[始皇](../participation/emperor_address.jpg)、[蒙毅](../participation/meng_presents.jpg)、[赵明](../participation/zhao_confess.jpg)
- 面部、手部及眼球的基础拓扑、面部变形与棕色虹膜来自 MakeHuman。制作时调整了轮廓、眼形、贴图坐标和细分。源版本为 a8bc2d54ff0ac92e78ff71431b1023eda42bf482，素材以 CC0 发布。[MakeHuman](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482)、[许可全文](MakeHuman-CC0.txt)

## 环境设定与模型

[西域关隘设定图](../../docs/art/western-pass.jpg)确定了左侧层岩、右侧夯土关楼、浅溪木桥和暖侧光的构图。[地区与宫殿设定图](../../docs/art/expedition-regions.jpg)确定了草原毡帐、绿洲布棚、季风竹林与吊脚屋、河谷石渠、海港和宫殿的建筑轮廓与色调。两张图均为本项目生成的美术设计稿。

关楼、层岩、桥架、石井、毡帐、棕榈、拱渠、斗栱和帷幔使用独立 GLB 网格。岩壁、夯土、瓦面和砾土的表面图依照西域设定生成，细部法线由相应表面的明暗导出。植被将带透明通道的叶簇分布在三维枝干上。天空与遥远山线来自各地区的全景贴图。模型使用相对路径引用 environment、materials 和 surfaces 中的共享材质。

西域关隘以设定图的桥头视点为基准。峡谷、分层远山与前景岩块使用 `yumen_canyon.glb`，关楼与雉堞使用 `yumen_fort.glb`。这些网格的可见面沿用原画的岩层与砌筑纹理，背坡、屋顶侧面及门洞另有厚度和材质。两侧的常驻桥架由 `yumen_bridge_abutments.glb` 提供，横板和断口根据当前修复状态单独装配。道路与河岸颜色烘焙在世界坐标图集内。河面、烽烟、车队和桥上的行动由游戏实时绘制。西域轮廓网格保留原始细节，以免自动简化破坏相邻山层的轮廓。

季风河谷沿用[军医营与取水岸设定图](../../docs/art/monsoon-valley.jpg)。高脚屋、草顶、诊席、栈台、药船、系缆与转运简簿使用独立三维网格。竹节、蕨叶和岸边芋叶有实体轮廓，乔木的末级枝叶使用带透明通道的贴图。远山网格沿林冠分层。河面从镜像相机读取两岸景物。调查现场与行军地图共用这座营房、渡船和码头。草顶、竹皮、枝叶、湿泥砾岸、玄武岩和山林参考图均为本项目生成素材。

## 欧罗巴河谷与议约大厅

[河谷设定](../../docs/art/europe-valley.jpg)确定溪岸、山城和水道桥的透视。十七跨石渠沿河谷架设，基座随地形落地，两侧渠首嵌入山坡。桥下能看到券石、拱腹和墩身，城外驿路能望见议约大厅。旧城桥使用单独的石砌桥架和随派工状态修复的桥板。

[议约大厅原画](../expedition/roman_archive.jpg)确定门洞、柱廊、递信桌和使节的站位。行军目的地与调查入口共用厅堂、使节、案桌、表决蜡板与自治约章。问话标记依三维物件投影。山谷设定、砌石、牧草、橡叶、山景与书记官面部参考均为本项目制作；人物面部基础网格沿用前述 MakeHuman 版本。

书记官沿用本项目 MakeHuman 来源的脸部和手部拓扑。案前近景设定依原有厅堂原画补绘，作为衣褶、握持和肤色取样依据。运行 `python3 tools/art/build_roman_secretary.py`（NumPy、Pillow）可重建完整的 `roman_secretary.glb`。文件包含衣袍、头部、发束、可眨动的眼睑和带递信形变的手臂。朱封和赭封分别使用独立网格 `roman_sealed_letter.glb` 和 `roman_ochre_letter.glb`。场景根据同一动作进度移动朱封、手指和取证位置，赭封留案供对照。脚本也从头模已有面部三角面取样，生成有内腔的 `roman_scribe_mouth.glb`。门边两位见证人的衣袍、站姿和听证形变用 `python3 tools/art/build_roman_delegates.py` 重建。[案前近景设定](../../docs/art/roman-secretary-letter.jpg)

水道桥近景使用[拱腹与渠墩设定](../../docs/art/europe-aqueduct-undercroft.jpg)。这张设定以原有河谷图为参考补绘，保留了秋日来光和浅色石灰岩。石灰华底色另以 ImageGen 生成为正视、匀光的孔隙岩样。运行 `python3 tools/art/build_europe_aqueduct.py`（NumPy、Pillow）会从岩样生成细部法线，并重建拱券、三种支承构件、两种溪石与两种岸草。潮痕按场景水位计算，墩身风化按各自的坡面高度计算。第五章运输观景进入「水道桥下」后可点「走到墩脚」近看，再点「仰看拱腹」返回。

## 美洲港湾与登陆泊位

[港湾设计图](../../docs/art/ocean-harbor.jpg)确定渔栈、礁线、外海帆船与海岬的主机位。[登陆调查原画](../expedition/ocean_landfall.jpg)确定反向泊位与写有三份记录的海图案。海岬有独立的岩坡与背面，潮间带使用按平面位置重建的连续高程。湿岩在离开主机位时使用玄武岩瓦片和细部法线。波纹、碎浪、近岸倒影和系泊船的升沉由场景实时计算。

渔栈、验船跳板、三艘收帆船、海图案、罗盘和测量架均有实体网格。护航队完成巡防后布设信标，粮船靠稳后放下装卸跳板。海港人员沿用前述 MakeHuman 头部基础，另制短褐、草帽、绑腿及作业姿势。海岬、环形天空、主镜头云层和潮间带岩石材质均由本项目制作。

[渔栈低机位设定](../../docs/art/harbor-low-reef.jpg)由本项目按港湾原画补绘生成。运行 `python3 tools/art/build_harbor_reef.py`（NumPy、Pillow）可从归档高程 `tools/art/harbor_reef_survey.png` 重建潮礁的断层、附着贝类、海藻和泡沫纹理，并校准木桩下端。模型导入后运行 `godot --headless --path . -s tools/art/bake_harbor_shallows.gd` 可用实际海床和礁石三角面重新生成水深图。

运行 `python3 tools/art/finish_harbor_pier.py` 可按渔栈各构件的长轴校木纹，依据实际桩轴生成附着的海藻与藤壶。`tools/art/build_harbor_cape.py` 生成独立林岬和不规则树冠，坡面色彩采自本项目港湾设定。烘焙海床的 Godot 脚本同时生成三个潮位的岸线距离图。水面按波浪所在位置混合三档岸线，在水下浅台和岩缝中展开并回收泡沫。

远洋校尉使用[第六章持簿设定](../../docs/art/harbor-navigator.jpg)和同一角色的[正面肤色参考](../../docs/art/harbor-navigator-face.jpg)。`python3 tools/art/build_harbor_navigator.py` 从项目已收录的 MakeHuman 港工头部拓扑生成独立面貌、采色材质、甲片与铆钉、分层头发、手套和测深页，并把眨眼、持簿的形变写入同一个 `harbor_navigator.glb`。测深页使用项目字体，动作中的手指与页角共用纸张坐标。模型同时出现在第六章现场和运输观景的登陆泊位。

## 地表与建筑材质

本项目复用的岩石、木材和石砌表面含有 Poly Haven 的 CC0 采样。当前可玩地表另有按地区设定生成的砾土、草皮、河岸和沙滩颜色与法线。宫殿的柱础使用砂岩颜色和法线。[使用许可](https://polyhaven.com/license)

| 游戏材质 | 来源 |
| --- | --- |
| 沙地 | [Dry Ground Rocks](https://polyhaven.com/a/dry_ground_rocks) |
| 林地 | [Forest Floor](https://polyhaven.com/a/forest_floor) |
| 崖面 | [Rocky Terrain 02](https://polyhaven.com/a/rocky_terrain_02) |
| 木梁与车船 | [Weathered Brown Planks](https://polyhaven.com/a/weathered_brown_planks) |
| 夯台石砌与柱础 | [Large Sandstone Blocks](https://polyhaven.com/a/large_sandstone_blocks) |

在编辑器或建模软件中移动 GLB 时，需一并保留其引用的贴图目录。

## 玉门军帐与断桥调查

西域军帐另有具名角色[赵明](../../docs/art/zhao-turnaround.jpg)。他的眼睑和嘴部有变形目标，两手根据军报边缘的位置摆动。军帐结构、军案、油灯、坐凳和折纸依据项目内的[军帐设计](../expedition/yumen_command.jpg)搭建。

[断桥与高地](../expedition/yumen_bridge.jpg)和行军通过 `YumenPass` 使用同一处河沟、货车和高地商道。两侧桥墩常驻，破损扶栏和补回的桥段各有模型。工匠完成工作时切换桥板和扶栏，读档后依据已执行的推演命令还原。

在第一章「断桥与高地」可切到溪岸看同一套支架、断木纤维、绳头和补梁。桥头调查与运输均使用一板约 1.70 米宽的 `yumen_deck_board.glb`。西域运粮车与调查车共用 0.944 米轮距。

河湾弯道与两级石坎的参数由 `YumenPass` 和离线河床制作脚本共用。湿岸、探出水面的石坎及绕石水迹记录在同一套河床坐标内。上游运输与桥底调查分别按实际水位生成倒影。[河湾与四处地标](../../docs/modeling-review/玉门关-河湾水位与四处地标实拍.jpg)

玉门关楼由 [build_yumen_gatehouse.py](../../tools/art/build_yumen_gatehouse.py) 在现有城墙上生成四坡瓦顶、筒瓦搭接、承檐木构和实铺望楼。原画边旗的完好上半幅供染色和纹样取样，绑环固定在横杆上。三名守卒由 [build_yumen_watch.py](../../tools/art/build_yumen_watch.py) 生成，沿用军队的面部贴图，各有独立的服装、手势和重心。左侧守卒蹲在城垛，另两位站在望楼铺板上。山肩的修订在 [build_yumen_pass.py](../../tools/art/build_yumen_pass.py) 中，可单独重建峡谷。[檐下、守卒与实际运粮画面](../../docs/modeling-review/玉门关-檐下梁架与守卒实机对照.jpg)

东岸砌石翼墙与木桥架在同一坐标系内，土坡高程同时用于河岸模型和车轮接地检查。[关楼原画与实机](../../docs/modeling-review/玉门关楼-原画与改前改后实机.jpg)

在项目根目录运行 `python3 tools/art/build_yumen_pass.py` 可重建峡谷、河床、桥架、断口、补梁和桥板，依赖 NumPy 与 Pillow。保留现有 `yumen_canyon.glb` 中五个登记在原画上的正面网格作为输入，侧后面按岩层与山脊控制线重建。三层山脊保存在 `tools/art/yumen_ridgelines.json`，河道取样点来自 `scripts/terrain/yumen_pass.gd`。[桥底设定](../../docs/art/yumen-bridge-underpass.jpg) · [实机与灰模](../../docs/modeling-review/玉门关-崖背桥底与通车实机.jpg) · [河床与桥架剖面](../../docs/modeling-review/玉门断桥-河床与桥架剖面.png)

## 始皇、霍去病与坐骑

人物模型以项目自己的[霍去病图鉴](../portraits/huoqubing.jpg)、[始皇朝见原画](../participation/emperor_address.jpg)及两人的[武将转面](../../docs/art/huoqubing-turnaround.jpg)、[帝王转面](../../docs/art/emperor-turnaround.jpg)为依据。头部按正面宽度、侧面鼻梁、下颌和后脑剖面重建。霍去病的发簪和肩甲、始皇的冠板和前后垂旒有独立的立体轮廓。眼神与表情纹理目前固定。

两个 GLB 采用同名的层级关节。头、上臂、前臂、手和双腿可分别摆位。始皇的坐姿衣摆覆盖膝部，站姿衣摆供宫殿行走使用。御案、竹简和玉玺均按米建模，落玺姿势以案上竹简的高度校准。军马头部按[正侧面参考](../../docs/art/cavalry-horse-turnaround.jpg)制作。牵马时缰绳两端由马衔环和手部关节实时定位。

第一章开场第二句可看始皇御前执简，完成前两章后可从沙盘招贤进入霍去病的营地。沙盘的「招贤 / 选择随行 → 人物模型」可单独对照两人与原画，拖动转面，并切换全身、半身及光照。原版图鉴也可从霍去病卡片打开他的模型。

### 船商会所与商市码头

[第三章现场原画](../expedition/market_port.jpg)定下账案、柱列、装卸工和帆船的主机位。[服装设定](../../docs/art/guild-costumes.jpg)保留沙赫的酒红交领袍和蒙毅的面相，为蒙毅补了赴港时的深蓝甲装。[港工作业服](../../docs/art/guild-dockhands.jpg)用于两个搬运者的脸、头巾、卷袖和交叠粗布衣。三维角色使用不同角度的表面采样，桌、手、手臂、布料和甲片有独立几何。

调查现场用 `guild_portico` 搭建石拱、后仓和木码头，`guild_accounts` 包含账案、三份可查原件、誊记小页与悬链铜秤。石板第二套 UV 记录近处家具、柱脚与人物遮住的环境光。`hero_shahe` 与 `hero_meng_quay` 有可转动的头颈与双臂，以及眼睑、口形。沙赫的袍身与衣摆用 `shahe_seated_robe`，双袖用 `shahe_seated_sleeves` 随右手沿纸页移动。蒙毅的港口甲片使用独立甲缘、系绳和扣件。实机对照从问话触发的同一组摄影机取景。[原型与返修前后](../../docs/modeling-review/第三章会所-沙赫与蒙毅原型及实机.jpg)

沙赫和蒙毅的头模切出眼裂，虹膜沿独立眼球曲面移动。会所问话时两人看向镜头，停顿时沙赫回看账页、蒙毅看向沙赫。终章蒙毅共用这套头模和眼睑。[眼部原型和实机眨眼](../../docs/modeling-review/第三章会所-视线与眨眼实机.jpg)

`guild_quay_lifters` 的两名工人与货袋共用提拉形变，脚留在地上，袋绳随手升起。`guild_wharf_carrier` 用于栈台的肩扛姿态。

行军沙盘用较短的两跨 `guild_quayside_arcade`，共用相同的柱石比例、账案、沙赫、港工和帆船。第三章运输的「观景」中可按「看码头会所」前往水边，再按「回商市」返回街道。


## 咸阳宫的建筑与御案

第一章御前剧情与第三人称朝堂共用 `xianyang_hall.glb`。正面构图依据[宫殿原画](../cinematic/palace.jpg)，殿门、雨庭与远门参考[南门反向设计](../../docs/art/xianyang-south-gate.jpg)。双扇门、柱梁、斗栱、御阶、御案与带山脊起伏的地图均有厚度。殿内地面另用一套 UV 记录柱础、御阶与桌脚的环境遮蔽，运行时按视角叠加低分辨率倒影。

前景舆图案与御座前书案分别放置。近处青灯面板和柱身云纹裁自同幅宫殿原画。铜饰沿原画剪影贴合柱身，漆案以独立墨线纹理标出地图的金属镶线。御前始皇的造型依据项目御前对白原画、始皇转面和已有冠冕。前后冕旒分别在冠板边缘悬挂。转面原画的脸和耳轮在同一圈头部网格上衔接，短须贴合下颌。独立虹膜材质根据眼球到奏事位和竹简的方向移动。朝服交领使用转面照片中的卷云纹。两只袖子分别制作了屈肘中段和到达案面的形变，按手腕与竹简的距离衔接。脸、眼睑、冕旒、朝服、双袖及双手由 `tools/art/build_xianyang_sovereign.py` 生成。

在项目根目录运行 `python3 tools/art/build_xianyang_hall.py` 可重新生成建筑模型与地面遮蔽图，所需 Python 包为 NumPy 与 Pillow。漆木、青铜、石材、地图、奏简及雨天远景在同目录的 `environment/` 下。[殿门至御座纵剖](../../docs/modeling-review/咸阳宫-殿门至御座纵剖.png)标出案高、柱距与人物身高。


## 草原周边的雪山

第二章运输观景与草原降营使用同一份 `steppe_winter_divide.glb`。三层山脊有各自的峰线、向阳坡与背坡。正面沿用原画定位的山峰，两侧与背面分别按[西侧双峰](../../docs/modeling-review/草原侧后方山脊-补充设定.png)、[背向山口](../../docs/modeling-review/草原背向山口-补充设定.png)、[东侧石脊](../../docs/modeling-review/草原东侧石脊-补充设定.png)补全。雪纹按顶点相对营地的方位和仰角展开，游戏相机移动时贴图跟随山体。运行 `python3 tools/art/build_steppe_divide.py` 可由三幅设定重建山体与颜色图集，依赖 NumPy 与 Pillow。[昼夜与三向实机对照](../../docs/modeling-review/草原雪山-三向设定与实机转镜.jpg)


## 草原冻河片岩

`steppe_ranges.glb` 的两处近岸岩体以原有正面测绘网格为控制面，沿顶部与两条侧边生成层状背坡，岩缝内有独立的薄片和枯草。岸边的 `steppe_split_stone.glb`、`steppe_stream_pebble.glb` 逐石贴地实例化。可用 `python3 tools/art/build_steppe_bank.py` 重建以上三份模型，需要 NumPy 和现有测绘网格。第二章车队沿岩脚西侧列队，从起点行至岔路和桥头。[原画与通车实机](../../docs/modeling-review/草原片岩-岸坡与粮车实机.jpg)


## 草原守骑与乌勒

在项目根目录运行 `python3 tools/art/build_steppe_scout.py`，可用 NumPy 和 Pillow 从[守骑设定](../../docs/art/steppe-scout-study.jpg)重建 `watch_mounted_scout.glb` 和四张人物贴图。设定使用 ImageGen 生成，内容为原创古代草原青年守骑的正面、左侧面和羊皮手套执扁缰近景，采用中性棚光、炭色毡帽与棕色毛沿。两条缰带从同一匹马的衔环出发，两手收紧时衔环端不动。模型的两个形变分别驱动转头与收缰。

`tools/art/refine_ule.py` 对现有乌勒模型修整面颊和披肩，用相同的表面偏移校准眨眼与口形。脸部修整后运行 `tools/art/build_ule_neckline.py` 可重建可转动的颈项、黑毡领口、甲片和毛束。毡面直接接在胸甲的上边缘。独立披肩保留毡领与胸甲的接缝，左肩毛层随举牌的手臂抬起。双手按绳环与放松两种姿势分别制作，肤色取自同一份乌勒转面。脚本保留头部的对白与眨眼变形，支持从旧版及已重建的模型重复运行。第二章营门可走近守骑，进帐问话可见乌勒的毛领与肩甲。[游戏截图与人物设定](../../docs/modeling-review/草原守骑与乌勒-设定与实机.jpg)


## 季风药船与湿岸

在项目根目录运行 `python3 tools/art/build_monsoon_landing.py`，可用 NumPy 重建药船、系缆、岸石和石板。船模的本地水面为 y=0，船长沿 z 轴，入水舷板和艏艉连到闭合龙骨。岸树根须跟随当前地形生成，石块的湿边由同一高程决定。

船篷使用 ImageGen 生成的[旧篾席底色贴图](environment/monsoon_split_reed.jpg)。生成描述为季风河谷古代药船的旧篾席，棕褐与稻草色、斜向交编、可辨纤维、平视材质扫描与均匀漫射光。药船靠营的系缆绕到外桩和舷边系柱，证物位置沿用船上药包的高度。[可玩机位和原画](../../docs/modeling-review/季风河谷-湿岸与药船实机.jpg)


### 季风河谷的岸路、栈板和竹林

从项目根目录运行 `python3 tools/art/build_monsoon_bamboo.py` 生成三种近岸竹竿、叶脉和干箨纹理，再运行 `python3 tools/art/build_monsoon_bank_path.py` 生成三种碎边石板、莎草和通向木梯的短栈道。两个脚本都使用 NumPy 和 Pillow。竹根和石板按真正绘出的三角地面放置。石道从湿岸缓升到军医营，短栈道与原有船梯共用第三级踏面。`python3 tools/art/build_monsoon_landing.py` 重建药船，水位附近的搭接舷板沿船壳分成干木和水湿木面。两个泊位的河纹分别取各自船位、船长轴和实际比例。[场景原画、改前和改后实机](../../docs/modeling-review/季风河谷-上岸石径与药船实机对照.jpg)

### 军医营建筑与诊案

`python3 tools/art/build_monsoon_clinic.py` 读取已有高脚屋的廊面及墙架，重建茅顶、椽木、后部药架和药罐，输出当前游戏使用的 `monsoon_clinic_house.glb`。`python3 tools/art/build_monsoon_physician.py` 从[本项目的军医设定图](../../docs/art/monsoon-physician.jpg)取得脸形、头巾、衣料和陶器颜色，生成头部、身体与陶罐、可变形的取样手臂以及诊案。两支脚本需要 NumPy 和 Pillow。调查和运输共用同一位军医，勺、握持它的手指、前臂和袖口使用相互配准的低、高姿势。[原画和屋顶实拍](../../docs/modeling-review/季风河谷-军医营屋脊与廊架实拍.jpg) · [取样动作实拍](../../docs/modeling-review/季风河谷-军医取样设定与实机动作.jpg)

<details><summary>军医人物设定的内置 ImageGen 提示词</summary>

Stylized-concept character modeling reference for an original Qin expedition game, widescreen triptych on muted taupe with no text. Same Chinese male riverside field physician about 55 in all views, narrow expressive brown eyes, broad cheekbones, short grey moustache and chin whiskers, dark hair knotted under a faded indigo cloth head wrap, ash flax cross-collar robe with dull teal hems, sash, rolled inner sleeve. Left third full frontal unobstructed bust looking straight ahead, right third in strict profile, middle shows three-quarter working posture lifting a small handled pottery dipper above a water jar on an examination table. Detailed cinematic ancient Chinese 3D anime game art, believable anatomy, carved individual features, tactile weave and soft neutral daylight. No writing, arrows or graphic frames.

</details>

## 季风河谷的侧后群山

在项目根目录运行 `python3 tools/art/build_monsoon_ridges.py`，可用 NumPy 和 Pillow 重建 `monsoon_forest_ranges.glb`、林带阔叶树 `monsoon_foothill_tree.glb` 和环谷底色图。原正面山景、[东侧岩肩](../../docs/art/monsoon-eastern-tributary.jpg)和[西侧鞍部](../../docs/art/monsoon-western-saddle.jpg)共同确定峰线、前后坡和沟谷深度。三个方向在交接处叠合，山麓沿真实地面布树。从第四章调查的药船机位、运输观景的整个转向都能看到同一套模型。[原画、灰模与实机复拍](../../docs/modeling-review/季风河谷-船后群山与整圈转镜.jpg)

补充山景与[林冠贴图](environment/monsoon_leaf_crowns.png)由 ImageGen 制作。西侧描述为阴天亚热带阔叶林的鞍部和双岩峰，东侧描述为带浅色岩肩的森林支流谷口，林冠描述为两簇阴天漫射光下、有疏透边缘的阔叶枝梢。叶簇固定在树模分叉处，转镜时可以看到厚度与枝间间隙。

## 终章御案与撤权台

用 NumPy 和 Pillow 运行 `python3 tools/art/build_paradox_court.py` 可生成终章厅室、御案与三处凭据、青铜记忆筒、归档匣盖、对照简、撤权台底座及四张材质图。石面与铜器参考项目终章原画和反向设定，三份简牍各有独立文字。

`ParadoxCourtView` 将调查与证物镜头放在同一座厅里，南极插曲取回原件后打开归档匣。`CoreSwitchboard` 按终章节点坐标生成七个接点与十二条铜路，近看时由推演中实际接通的线路控制闸刀和发光方向标。厅内远景使用同一底座与接点布局。

终章的御案坐姿由 `python3 tools/art/build_core_vestments.py` 重建。背幅与袖身共用金绣纹样，各自展开；高冠沿用始皇原有的脸、发际与颈部。手的上下表面沿同一圈轮廓收拢，指腹依实机桌高压平。衣领和肩袖使用呼吸形态，手单独挂在角色根节点。授权简逐片制作，书写面和竹片边沿共用轮廓，批注页使用同一张案上的实物近景。

## 会签见证人与南极时间舱

运行 `python3 tools/art/build_council_witnesses.py` 可重建蒙毅的会签朝服、执简袖、右手与复核简、两名侧席见证人及蒙毅共用头模。会签席的坐具、侧案与油火模型由 `tools/art/build_paradox_court.py` 生成。

运行 `python3 tools/art/build_antarctic_chamber.py` 可重建带圆窗与舱门的舱壳、冰隧道、舱底铭牌和封存匣。运行 `python3 tools/art/build_antarctic_courier.py` 可重建来自[使者设定](../../docs/art/antarctic-courier.jpg)的漆甲、披肩和头部。`AntarcticChamber` 和终章使用同一份对照简模型。正式裁定后，南极现场与终章归档分别呈现该分支的原件去向。

南极圆窗用有进深的内圈与霜沿围住外面的冰脊。立冰的截面来自多组相交的断裂平面，舱后冰道贯通至远侧冰坡。[断冰与积霜色板](../../docs/art/antarctic-fracture-frost.jpg)的四个区域分别提供浅层断冰、深色冰面、霜鳞与结霜铜件。使者模型含左右两个步态，头部绕颈根回望，走到门槛后恢复双足着地。

会签席的两名见证人依照[正侧背面设定](../../docs/art/council-witness-portraits.jpg)单独制作头形。蒙毅的胸襟纹样投射到布面，外袖、里袖与简牍保留各自形状。书记胸口的服装投射避开捧着的实物竹卷。[会签席实机](../../docs/modeling-review/终章会签-三人衣冠与执简实机.jpg)


## 蓬莱仙岛与汤和

蓬莱的金殿、临水廊、曲盖宝匣、泊船、石岸与两份星图由 `tools/art/build_penglai.py` 生成。汤和的图鉴三视图用来重建盔甲、脸与披风。人物源文件 `tools/art/build_penglai_tanghe.py` 分别导出前臂、手掌和头部，游戏用肩肘关节定位指下的航路。两份源文件可从项目根目录用安装了 NumPy 与 Pillow 的 Python 3.10 或更新版本运行，生成模型后由 Godot 导入。[蓬莱原画](../hidden/penglai.jpg) · [汤和角色设定](../../docs/art/penglai-tanghe.jpg) · [设计与游戏实拍](../../docs/modeling-review/蓬莱仙岛-金殿星图与返程舟实机.jpg)

## 大泽乡雨棚与户册

从项目根目录依次运行 `python3 tools/art/build_daze_register.py` 和 `python3 tools/art/build_daze_witnesses.py`，再用 Godot 导入。粮车、车轮、粮袋、总报、乡籍、雨棚与道路各自建模。公示的粮袋与私册可分别移出车和案，封区时换上封存卷。乡民和书吏有独立的身体与头部，眼球和面部采用项目内已注明来源的 MakeHuman 拓扑。简牍上的户名与户数为道具题字，游戏结算仍取七章剧情数据。[原画](../hidden/dazexiang.jpg) · [雨棚设定](../../docs/art/daze-household-register.jpg) · [角色与物件实拍](../../docs/modeling-review/大泽乡-粮车户册与三种处置实机.jpg)

雨巷的举火人与磨户分别有头脸、身体、举火手臂和收手手臂。运行 `python3 tools/art/build_daze_street.py` 会从两人的三面设定与既有面部拓扑生成模型，并生成使者袍服与巷边榆树。游戏按每个人的站位装配头和手臂，火焰和火光共用持火手的肩关节。[举火人设定](../../docs/art/daze-torchbearers.jpg) · [雨巷原画与实机](../../docs/modeling-review/大泽乡-雨巷举火与投影实机.jpg)

同一脚本也生成割苇老人、编筐人、蓑衣、手中木柄及路边草木。使者以原画取各高度的袍宽、袖口和垂褶，正面使用既有宫廷人物头部网格。可从两侧观察外袖、袖口内折和内外两层袍摆。[乡民面部设定](../../docs/art/daze-reedcutter-weaver.jpg) · [近景实拍](../../docs/modeling-review/大泽乡-举火队形与使者肩袖返修.jpg)
