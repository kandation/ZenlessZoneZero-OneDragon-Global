from enum import Enum

from cv2.typing import MatLike

from one_dragon.utils.i18_utils import gt


class AgentTypeEnum(Enum):

    ATTACK = '强攻'
    STUN = '击破'
    SUPPORT = '支援'
    DEFENSE = '防护'
    ANOMALY = '异常'
    RUPTURE = '命破'
    UNKNOWN = '未知'

    @classmethod
    def from_name(cls, name):
        if name in AgentTypeEnum.__members__:
            return cls[name]
        else:
            return cls.UNKNOWN


class DmgTypeEnum(Enum):

    ELECTRIC = '电属性'
    ETHER = '以太属性'
    PHYSICAL = '物理属性'
    FIRE = '火属性'
    ICE = '冰属性'
    WIND = '风属性'
    LUMIFLUX = '流明属性'
    UNKNOWN = '未知'

    @classmethod
    def from_name(cls, name):
        if name in DmgTypeEnum.__members__:
            return cls[name]
        else:
            return cls.UNKNOWN

    @classmethod
    def from_value(cls, value: str):
        for name in DmgTypeEnum.__members__:
            enum = cls[name]
            if enum.value == value:
                return enum

        return cls.UNKNOWN


class RareTypeEnum(Enum):

    S = 'S'
    A = 'A'
    UNKNOWN = '未知'

    @classmethod
    def from_name(cls, name):
        if name in RareTypeEnum.__members__:
            return cls[name]
        else:
            return cls.UNKNOWN


class AgentStateCheckWay(Enum):

    COLOR_RANGE_CONNECT = 1  # See code.
    BACKGROUND_GRAY_RANGE_LENGTH = 2  # See code.
    COLOR_RANGE_EXIST = 3  # See code.
    FOREGROUND_COLOR_RANGE_LENGTH = 4  # See code.
    FOREGROUND_GRAY_RANGE_LENGTH = 5  # See code.
    TEMPLATE_FOUND = 6  # See code.
    TEMPLATE_NOT_FOUND = 7  # See code.
    COLOR_CHANNEL_MAX_RANGE_EXIST = 8  # See code.
    COLOR_CHANNEL_EQUAL_RANGE_CONNECT = 9  # See code.


class AgentStateDef:

    def __init__(self, state_name: str,
                 check_way: AgentStateCheckWay,
                 template_id: str,
                 lower_color: MatLike | tuple | int = None,
                 upper_color: MatLike | tuple | int = None,
                 hsv_color: MatLike | tuple | int = None,
                 hsv_color_diff: MatLike | tuple | int = None,
                 connect_cnt: int | None = None,
                 split_color_range: list[MatLike | int] | None = None,
                 max_length: int = 100,
                 min_value_trigger_state: int | None = None,
                 template_threshold: float | None = None,
                 clear_on_zero: bool = False,  # ，0，
                 ):
        self.state_name: str = state_name
        self.template_id: str = template_id
        self.check_way: AgentStateCheckWay = check_way

        # RGB
        self.lower_color: MatLike | int = lower_color
        self.upper_color: MatLike | int = upper_color

        # HVS
        self.hsv_color: MatLike | int = hsv_color
        self.hsv_color_diff: MatLike | int = hsv_color_diff

        # See code.
        self.split_color_range: list[MatLike | int] | None = split_color_range

        # See code.
        self.connect_cnt: int | None = connect_cnt

        # 120
        self.max_length: int = max_length

        # See code.
        self.min_value_trigger_state: int = 0  # 0
        if min_value_trigger_state is not None:
            self.min_value_trigger_state = min_value_trigger_state
        elif self.check_way == AgentStateCheckWay.COLOR_RANGE_EXIST:
            # 1
            self.min_value_trigger_state = 1

        # See code.
        self.template_threshold: float = template_threshold


class CommonAgentStateEnum(Enum):

    ENERGY_31 = AgentStateDef('前台-能量', AgentStateCheckWay.FOREGROUND_GRAY_RANGE_LENGTH,
                              lower_color=90, upper_color=255, template_id='energy_3_1',
                              split_color_range=[0, 30], max_length=120)
    ENERGY_32 = AgentStateDef('后台-1-能量', AgentStateCheckWay.FOREGROUND_GRAY_RANGE_LENGTH,
                              lower_color=90, upper_color=255, template_id='energy_3_2',
                              split_color_range=[0, 30], max_length=120)
    ENERGY_33 = AgentStateDef('后台-2-能量', AgentStateCheckWay.FOREGROUND_GRAY_RANGE_LENGTH,
                              lower_color=90, upper_color=255, template_id='energy_3_3',
                              split_color_range=[0, 30], max_length=120)
    ENERGY_21 = AgentStateDef('前台-能量', AgentStateCheckWay.FOREGROUND_GRAY_RANGE_LENGTH,
                              lower_color=90, upper_color=255, template_id='energy_2_1',
                              split_color_range=[0, 30], max_length=120)
    ENERGY_22 = AgentStateDef('后台-1-能量', AgentStateCheckWay.FOREGROUND_GRAY_RANGE_LENGTH,
                              lower_color=90, upper_color=255, template_id='energy_2_2',
                              split_color_range=[0, 30], max_length=120)

    SPECIAL_31 = AgentStateDef('前台-特殊技可用', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                               template_id='special_3_1', hsv_color=(0, 0, 255), hsv_color_diff=(90, 255, 50),
                                     connect_cnt=200)
    SPECIAL_32 = AgentStateDef('后台-1-特殊技可用', AgentStateCheckWay.COLOR_CHANNEL_MAX_RANGE_EXIST,
                               template_id='energy_3_2', min_value_trigger_state=0,  # See code.
                               lower_color=150, upper_color=255, connect_cnt=10)
    SPECIAL_33 = AgentStateDef('后台-2-特殊技可用', AgentStateCheckWay.COLOR_CHANNEL_MAX_RANGE_EXIST,
                               template_id = 'energy_3_3', min_value_trigger_state=0,  # See code.
                               lower_color=150, upper_color=255, connect_cnt=10)
    SPECIAL_21 = AgentStateDef('前台-特殊技可用', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                               template_id='special_3_1', hsv_color=(0, 0, 255), hsv_color_diff=(90, 255, 50),
                                     connect_cnt=200)
    SPECIAL_22 = AgentStateDef('后台-1-特殊技可用', AgentStateCheckWay.COLOR_CHANNEL_MAX_RANGE_EXIST,
                               template_id='energy_2_2', min_value_trigger_state=0,  # See code.
                               lower_color=150, upper_color=255, connect_cnt=10)

    ULTIMATE_31 = AgentStateDef('前台-终结技可用', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                template_id='ultimate_3_1', hsv_color=(0, 0, 255), hsv_color_diff=(90, 255, 50),
                                     connect_cnt=1000)
    ULTIMATE_32 = AgentStateDef('后台-1-终结技可用', AgentStateCheckWay.COLOR_RANGE_EXIST,
                                template_id='ultimate_3_2', min_value_trigger_state=0,  # See code.
                                lower_color=(250, 150, 20), upper_color=(255, 255, 70), connect_cnt=5)
    ULTIMATE_33 = AgentStateDef('后台-2-终结技可用', AgentStateCheckWay.COLOR_RANGE_EXIST,
                                template_id='ultimate_3_3', min_value_trigger_state=0,  # See code.
                                lower_color=(250, 150, 20), upper_color=(255, 255, 70), connect_cnt=5)
    ULTIMATE_21 = AgentStateDef('前台-终结技可用', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                template_id='ultimate_3_1', hsv_color=(0, 0, 255), hsv_color_diff=(90, 255, 50),
                                     connect_cnt=1000)
    ULTIMATE_22 = AgentStateDef('后台-1-终结技可用', AgentStateCheckWay.COLOR_RANGE_EXIST,
                                template_id='ultimate_2_2', min_value_trigger_state=0,  # See code.
                                lower_color=(250, 150, 20), upper_color=(255, 255, 70), connect_cnt=5)

    LIFE_DEDUCTION_31 = AgentStateDef('前台-血量扣减', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                   lower_color=(140, 30, 30), upper_color=(160, 50, 50), template_id='life_deduction_3_1',
                                   min_value_trigger_state=1)
    LIFE_DEDUCTION_21 = AgentStateDef('前台-血量扣减', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                   lower_color=(140, 30, 30), upper_color=(160, 50, 50), template_id='life_deduction_2_1',
                                   min_value_trigger_state=1)

    GUARD_BREAK = AgentStateDef('格挡-破碎', AgentStateCheckWay.COLOR_CHANNEL_EQUAL_RANGE_CONNECT,
                              template_id='guard_break', min_value_trigger_state=0,
                              lower_color=0, upper_color=255, connect_cnt=10000)  # See code.

    SWITCH_BAN = AgentStateDef('切人-冷却', AgentStateCheckWay.COLOR_RANGE_EXIST,
                              template_id='switch_ban', min_value_trigger_state=0,
                              hsv_color=(45, 35, 85), hsv_color_diff=(45, 50, 93),
                              connect_cnt=2000)


class Agent:

    def __init__(self, agent_id: str, agent_name: str,
                 rare_type: RareTypeEnum,
                 agent_type: AgentTypeEnum,
                 dmg_type: DmgTypeEnum,
                 template_id_list: list[str],
                 state_list: list[AgentStateDef] | None = None,
                 ):
        """
        Agent
        """
        self.agent_id: str = agent_id  # See code.
        # ID  context
        # template_id_list， + python
        self.template_id: str = agent_id
        self.agent_name: str = agent_name  # See code.
        self.rare_type: RareTypeEnum = rare_type  # See code.

        self.agent_type: AgentTypeEnum = agent_type  # See code.
        self.dmg_type: DmgTypeEnum = dmg_type  # See code.

        self.template_id_list: list[str] = template_id_list  # ID
        self.state_list: list[AgentStateDef] = state_list  # See code.

    @property
    def agent_type_str(self) -> str:
        return gt(self.agent_type.value)


class AgentEnum(Enum):

    ANBY = Agent('anby', '安比', RareTypeEnum.A, AgentTypeEnum.STUN, DmgTypeEnum.ELECTRIC, ['anby'])
    ANTON = Agent('anton', '安东', RareTypeEnum.A, AgentTypeEnum.ATTACK, DmgTypeEnum.ELECTRIC, ['anton'])
    BEN = Agent('ben', '本', RareTypeEnum.A, AgentTypeEnum.DEFENSE, DmgTypeEnum.FIRE, ['ben'])
    BILLY = Agent('billy', '比利', RareTypeEnum.A, AgentTypeEnum.ATTACK, DmgTypeEnum.ELECTRIC, ['billy'])
    CORIN = Agent('corin', '可琳', RareTypeEnum.A, AgentTypeEnum.ATTACK, DmgTypeEnum.PHYSICAL, ['corin'])
    ELLEN = Agent('ellen', '艾莲', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ICE, ['ellen', 'ellen_on_campus'],
                  state_list=[AgentStateDef('艾莲-急冻充能', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                            template_id='ellen', lower_color=(200, 245, 250), upper_color=(255, 255, 255), connect_cnt=2)])
    GRACE = Agent('grace', '格莉丝', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.ELECTRIC, ['grace'],
                      state_list=[AgentStateDef('格莉丝-电能', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                                template_id='grace',
                                                hsv_color=(0, 255, 255), hsv_color_diff=(20, 255, 50),
                                                connect_cnt=2)])
    KOLEDA = Agent('koleda', '珂蕾妲', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.FIRE, ['koleda'])
    LUCY = Agent('lucy', '露西', RareTypeEnum.A, AgentTypeEnum.SUPPORT, DmgTypeEnum.FIRE, ['lucy'])
    LYCAON = Agent('lycaon', '莱卡恩', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.ICE, ['lycaon'])
    NEKOMATA = Agent('nekomata', '猫又', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.PHYSICAL, ['nekomata'])
    NICOLE = Agent('nicole', '妮可', RareTypeEnum.A, AgentTypeEnum.SUPPORT, DmgTypeEnum.ETHER, ['nicole', 'nicole_cunning_cutie'],)
    PIPER = Agent('piper', '派派', RareTypeEnum.A, AgentTypeEnum.ANOMALY, DmgTypeEnum.PHYSICAL, ['piper'])
    RINA = Agent('rina', '丽娜', RareTypeEnum.S, AgentTypeEnum.SUPPORT, DmgTypeEnum.ELECTRIC, ['rina'])
    SOLDIER_11 = Agent('soldier_11', '11号', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.FIRE, ['soldier_11'])
    SOUKAKU = Agent('soukaku', '苍角', RareTypeEnum.A, AgentTypeEnum.SUPPORT, DmgTypeEnum.ICE, ['soukaku'],
                  state_list=[AgentStateDef('苍角-涡流', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                            template_id='soukaku', lower_color=(0, 220, 220), upper_color=(175, 255, 255), connect_cnt=15)])

    ZHU_YUAN = Agent('zhu_yuan', '朱鸢', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ETHER, ['zhu_yuan'],
                     state_list=[AgentStateDef('朱鸢-子弹数', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                               template_id='zhu_yuan', lower_color=(240, 60, 0), upper_color=(255, 180, 20), connect_cnt=5)])

    QINGYI = Agent('qingyi', '青衣', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.ELECTRIC, ['qingyi'],
                     state_list=[AgentStateDef('青衣-电压', AgentStateCheckWay.BACKGROUND_GRAY_RANGE_LENGTH,
                                               template_id='qingyi', lower_color=0, upper_color=70)])

    JANE_DOE = Agent('jane_doe', '简', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.PHYSICAL, ['jane_doe', 'jane_doe_nocturne_of_light'],
                     state_list=[AgentStateDef('简-萨霍夫跳', AgentStateCheckWay.COLOR_RANGE_EXIST,
                                               template_id='jane_attack', lower_color=(100, 20, 20), upper_color=(255, 255, 255), connect_cnt=20),
                                 AgentStateDef('简-狂热心流', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                               template_id='jane_red', lower_color=(200, 20, 20), upper_color=(255, 255, 255), connect_cnt=10)
                                 ])

    SETH_LOWELL = Agent('seth_lowell', '赛斯', RareTypeEnum.A, AgentTypeEnum.DEFENSE, DmgTypeEnum.ELECTRIC, ['seth_lowell'],
                     state_list=[AgentStateDef('赛斯-意气', AgentStateCheckWay.BACKGROUND_GRAY_RANGE_LENGTH,
                                               template_id='seth_lowell', lower_color=0, upper_color=10)])

    CAESAR_KING = Agent('caesar_king', '凯撒', RareTypeEnum.S, AgentTypeEnum.DEFENSE, DmgTypeEnum.PHYSICAL, ['caesar_king'])

    BURNICE_WHITE = Agent('burnice_white', '柏妮思', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.FIRE, ['burnice_white'],
                          state_list=[AgentStateDef('柏妮思-燃点', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                                    template_id='burnice_white',
                                                    hsv_color=(20, 255, 255), hsv_color_diff=(20, 200, 100),
                                                    max_length=100)
                                      ])

    YANAGI = Agent('yanagi', '柳', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.ELECTRIC, ['yanagi'])
    LIGHTER = Agent('lighter', '莱特', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.FIRE, ['lighter'],
                    state_list=[AgentStateDef('莱特-士气', AgentStateCheckWay.BACKGROUND_GRAY_RANGE_LENGTH,
                                              'lighter', lower_color=0, upper_color=50)])

    ASABA_HARUMASA = Agent('asaba_harumasa', '悠真', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ELECTRIC, ['asaba_harumasa'])
    HOSHIMI_MIYABI = Agent('hoshimi_miyabi', '雅', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.ICE, ['hoshimi_miyabi', 'hoshimi_miyabi_dignified_blossom'],
                           state_list=[AgentStateDef('雅-落霜', AgentStateCheckWay.COLOR_RANGE_CONNECT,'hoshimi_miyabi',
                                                     hsv_color=(90,255,255), hsv_color_diff=(60,255,50), connect_cnt=5)])

    ASTRA_YAO = Agent('astra_yao', '耀嘉音', RareTypeEnum.S, AgentTypeEnum.SUPPORT, DmgTypeEnum.ETHER, ['astra_yao', 'astra_yao_chandelier'],)

    EVELYN_CHEVALIER = Agent('evelyn_chevalier', '伊芙琳', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.FIRE, ['evelyn_chevalier'],
                             state_list=[
                                 AgentStateDef('伊芙琳-燎火', AgentStateCheckWay.BACKGROUND_GRAY_RANGE_LENGTH,
                                               'evelyn_chevalier_1', lower_color=0, upper_color=30),
                                 AgentStateDef('伊芙琳-燎索点', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                               'evelyn_chevalier_2', lower_color=(70, 70, 70), upper_color=(255, 255, 255),
                                               connect_cnt=5)
                             ])

    SOLDIER_0_ANBY = Agent('soldier_0_anby', '零号安比', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ELECTRIC, ['soldier_0_anby'])

    PULCHRA = Agent('pulchra', '波可娜', RareTypeEnum.A, AgentTypeEnum.STUN, DmgTypeEnum.PHYSICAL, ['pulchra'],
                    state_list=[
                        AgentStateDef('波可娜-猎步', AgentStateCheckWay.COLOR_RANGE_CONNECT,'pulchra_hunter',
                                      lower_color=(200, 120, 30), upper_color=(255, 255, 255), connect_cnt=1)
                    ])

    TRIGGER = Agent('trigger', '扳机', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.ELECTRIC, ['trigger'],
                    state_list=[
                        AgentStateDef('扳机-绝意', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH, 'trigger',
                                      lower_color=(0, 50, 0), upper_color=(255, 255, 255))
                    ])

    VIVIAN = Agent('vivian', '薇薇安', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.ETHER, ['vivian', 'vivian_iris_of_the_shore'],
                    state_list=[
                        AgentStateDef('薇薇安-飞羽', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                    'vivian_master_1', lower_color=(150, 110, 170), upper_color=(255, 255, 255),
                                    connect_cnt=5),
                        AgentStateDef('薇薇安-护羽', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                    'vivian_master_2', lower_color=(170, 170, 200), upper_color=(255, 255, 255),
                                    connect_cnt=5)
                    ])

    HUGO_VLAD = Agent('hugo_vlad', '雨果', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ICE, ['hugo_vlad'])

    YIXUAN = Agent('yixuan', '仪玄', RareTypeEnum.S, AgentTypeEnum.RUPTURE, DmgTypeEnum.ETHER, ['yixuan', 'yixuan_trails_of_ink'],
                   state_list=[
                       AgentStateDef('仪玄-玄墨值', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                     template_id='yixuan_auric_Ink',
                                     hsv_color=(20, 127, 255), hsv_color_diff=(15, 128, 50),
                                     connect_cnt=10, min_value_trigger_state=0),
                       AgentStateDef('仪玄-术法值全满', AgentStateCheckWay.COLOR_RANGE_EXIST,
                                     template_id='yixuan_technique',
                                     hsv_color=(30, 0, 245), hsv_color_diff=(15, 245, 255),
                                     connect_cnt=10, min_value_trigger_state=0),
                       AgentStateDef('仪玄-术法值', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                     template_id='yixuan_technique',
                                     hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                     max_length=120)
                   ])

    PANYINHU = Agent('panyinhu', '潘引壶', RareTypeEnum.A, AgentTypeEnum.DEFENSE, DmgTypeEnum.PHYSICAL,
                     ['panyinhu', 'panyinhu_culinary_jewel'])

    JU_FUFU = Agent('ju_fufu', '橘福福', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.FIRE, ['ju_fufu'],
                    state_list=[
                        AgentStateDef('威风', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                      template_id='ju_fufu',
                                      hsv_color=(248,164,67), hsv_color_diff=(100,100,30),
                                      max_length=200)
                    ])

    YUZUHA = Agent('yuzuha', '浮波柚叶', RareTypeEnum.S, AgentTypeEnum.SUPPORT, DmgTypeEnum.PHYSICAL, ['yuzuha', 'yuzuha_tanuki_in_broad_daylight'],
                    state_list=[
                        AgentStateDef('柚叶-甜度点', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                    'yuzuha', lower_color=(221, 107, 113), upper_color=(255, 255, 255),
                                    connect_cnt=6)
                    ])

    ALICE = Agent('alice', '爱丽丝', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.PHYSICAL, ['alice', 'alice_sea_of_thyme'],
                    state_list=[
                        AgentStateDef('爱丽丝-剑仪', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                      template_id='alice',
                                      hsv_color=(90,255,0), hsv_color_diff=(89,254,255),
                                      max_length=300)
                    ])

    SEED = Agent('seed', '席德', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ELECTRIC, ['seed'],
                    state_list=[
                        AgentStateDef('席德-钢能', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                      template_id='seed',
                                      hsv_color=(90,255,255), hsv_color_diff=(89,55,55),
                                      max_length=150)
                    ])

    ORPHIE = Agent('orphie', '奥菲丝', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.FIRE, ['orphie'],
                    state_list=[
                        AgentStateDef('奥菲丝-蓄炎', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                      template_id='orphie',
                                      hsv_color=(90,255,255), hsv_color_diff=(89,255,55),
                                      max_length=125)
                    ])

    LUCIA = Agent('lucia', '卢西娅', RareTypeEnum.S, AgentTypeEnum.SUPPORT, DmgTypeEnum.ETHER, ['lucia'],
                    state_list=[
                        AgentStateDef('卢西娅-梦境值', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                      template_id='lucia',
                                      hsv_color=(133, 69, 255), hsv_color_diff=(17,97,0),
                                      max_length=100)
                    ])

    MANATO = Agent('manato', '真斗', RareTypeEnum.A, AgentTypeEnum.RUPTURE, DmgTypeEnum.FIRE, ['manato', 'manato_white_heart_silhouette'],
                        state_list=[
                            AgentStateDef('真斗-炽心', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                          template_id='manato',
                                          hsv_color=(20,255,255), hsv_color_diff=(15,255,55),
                                          max_length=100)
                        ])

    YIDHARI = Agent('yidhari', '伊德海莉', RareTypeEnum.S, AgentTypeEnum.RUPTURE, DmgTypeEnum.ICE, ['yidhari'],
                        state_list=[
                            AgentStateDef('伊德海莉-蓄力段数', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                    template_id='yidhari',
                                    hsv_color=(95, 100, 245), hsv_color_diff=(5, 125, 20),
                                    max_length=85)
                        ])

    DIALYN = Agent('dialyn', '琉音', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.PHYSICAL, ['dialyn'],
                   state_list=[
                       AgentStateDef('琉音-客诉', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                     template_id='dialyn_cc',
                                    hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                    connect_cnt=6),
                       AgentStateDef('琉音-好评', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                     template_id='dialyn_pr',
                                     hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                     max_length=120)
                   ])

    BANYUE = Agent('banyue', '般岳', RareTypeEnum.S, AgentTypeEnum.RUPTURE, DmgTypeEnum.FIRE, ['banyue'],
                   state_list=[
                       AgentStateDef('般岳-嗔火', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                     template_id='banyue_1',
                                     hsv_color=(23, 136, 177), hsv_color_diff=(7, 153, 156),
                                     max_length=120),
                       AgentStateDef('般岳-山威', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                     template_id='banyue_2',
                                     hsv_color=(10, 102, 130), hsv_color_diff=(10, 205, 244),
                                     connect_cnt=5)
                   ])

    ZHAO = Agent('zhao', '照', RareTypeEnum.S, AgentTypeEnum.DEFENSE, DmgTypeEnum.ICE, ['zhao'],
                 state_list=[
                     AgentStateDef('照-霜寒值', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                   template_id='zhao',
                                   hsv_color=(60,255,255), hsv_color_diff=(50, 255, 255),
                                   max_length=100)
                 ])

    SUNNA = Agent(
        "sunna",
        "千夏",
        RareTypeEnum.S,
        AgentTypeEnum.SUPPORT,
        DmgTypeEnum.PHYSICAL,
        ["sunna", "sunna_afternoon_tea_break"],
    )

    YESHUNGUANG = Agent(
        "yeshunguang",
        "叶瞬光",
        RareTypeEnum.S,
        AgentTypeEnum.ATTACK,
        DmgTypeEnum.PHYSICAL,
        ["yeshunguang", "yeshunguang_touch_of_dawnlight"],
        state_list=[
            AgentStateDef(
                "叶瞬光-明心境",
                AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                template_id="yeshunguang_mingxinjing",
                hsv_color=(113, 75, 255),
                hsv_color_diff=(10, 50, 50),
                max_length=120,
            ),
            AgentStateDef(
                "叶瞬光-常态",
                AgentStateCheckWay.TEMPLATE_FOUND,
                template_id="yeshunguang_normal",
                template_threshold=0.7,
            ),
            AgentStateDef(
                "叶瞬光-青溟剑势-红",
                AgentStateCheckWay.COLOR_RANGE_CONNECT,
                template_id="yeshunguang_qingming",
                hsv_color=(0, 0, 255),
                hsv_color_diff=(10, 10, 10),
                connect_cnt=2,
            ),
            AgentStateDef(
                "叶瞬光-青溟剑势-白",
                AgentStateCheckWay.COLOR_RANGE_CONNECT,
                template_id="yeshunguang_qingming_ex",
                hsv_color=(0, 0, 255),
                hsv_color_diff=(0, 0, 0),
                connect_cnt=10,
            ),
        ],
    )

    ARIA = Agent('aria', '爱芮', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.ETHER, ['aria', 'aria_discordant_note'],
                 state_list=[AgentStateDef('爱芮-应援能量', AgentStateCheckWay.COLOR_RANGE_CONNECT,
                                           template_id='aria_cheer_energy',
                                           hsv_color=(90, 255, 255), hsv_color_diff=(90, 200, 100),
                                           connect_cnt=2)])

    NANGONGYU = Agent('nangongyu', '南宫羽', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.ETHER, ['nangongyu', 'nangongyu_muse'],
                      state_list=[
                          AgentStateDef('南宫羽-重拍', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                        template_id='nangongyu',
                                        hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                        max_length=100)
                      ])

    CISSIA = Agent('cissia', '希希芙', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ELECTRIC, ['cissia'],
                   state_list=[])

    PROMEIA = Agent('promeia', '普罗米娅', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.ICE, ['promeia'],
                    state_list=[AgentStateDef('普罗米娅-霜刑', AgentStateCheckWay.COLOR_RANGE_CONNECT, 'promeia_ss',
                                              hsv_color=(0,255,255), hsv_color_diff=(90, 255, 50), connect_cnt=2)])

    VELINA = Agent('velina', '维琳娜', RareTypeEnum.S, AgentTypeEnum.ANOMALY, DmgTypeEnum.WIND, ['velina', 'velina_shade_of_leisure'],
                    state_list=[AgentStateDef('维琳娜-风华', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH, 'velina',
                                        hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                        max_length=135)
                      ])

    PYROIS_WISE = Agent('pyrois_wise', '佩洛伊斯', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.ETHER,
                        ['pyrois_wise'],
                        state_list=[AgentStateDef('佩洛伊斯-日珥', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                                  template_id='pyrois_wise',
                                                  hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                                  max_length=60)])

    STARLIGHT_BILLY_KID = Agent('starlight_billy_kid', '星辉比利', RareTypeEnum.S, AgentTypeEnum.ATTACK, DmgTypeEnum.PHYSICAL,
                                ['starlight_billy_kid'],
                                state_list=[AgentStateDef('星辉比利-决心', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                                          template_id='starlight_billy_kid',
                                                          hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                                          max_length=120)])

    NORMA = Agent('norma', '诺姆', RareTypeEnum.S, AgentTypeEnum.STUN, DmgTypeEnum.FIRE, ['norma'],
                  state_list=[AgentStateDef('诺姆-预热', AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                                            template_id='norma',
                                            hsv_color=(0, 255, 255), hsv_color_diff=(90, 220, 200),
                                            max_length=100)])

    REMIELLE = Agent(
        'remielle',
        '蕾米埃尔',
        RareTypeEnum.S,
        AgentTypeEnum.ANOMALY,
        DmgTypeEnum.LUMIFLUX,
        ['remielle', 'remielle_dark'],
        state_list=[
            AgentStateDef(
                '蕾米埃尔-浮晖',
                AgentStateCheckWay.FOREGROUND_COLOR_RANGE_LENGTH,
                template_id='remielle_floating_radiance',
                hsv_color=(150, 255, 255),
                hsv_color_diff=(30, 255, 200),
                max_length=100,
            ),
            AgentStateDef(
                '蕾米埃尔-虚曜',
                AgentStateCheckWay.COLOR_RANGE_CONNECT,
                template_id='remielle_voidflare',
                hsv_color=(150, 255, 255),
                hsv_color_diff=(30, 255, 200),
                connect_cnt=1,
            ),
        ],
    )
