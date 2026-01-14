#!/usr/bin/python3
import btfpy
import os

# ********** 蓝牙鼠标（BLE HID） **********
# 源码来自：https://github.com/petzval/btferret
#   需要 20 或更高版本
#   需要构建 btfpy.so 模块（见 README 的说明）
#
# 下载文件：
#   mouse.py
#   mouse.txt
#
# 编辑 mouse.txt，把 ADDRESS= 设为运行本代码的本机蓝牙地址
#
# 运行：
#   sudo python3 mouse.py
#
# 在手机/平板/PC 上连接名为 "HID" 的设备
#
# 本程序把 /dev/input/mouse0 的鼠标数据发送给客户端
#
# 本代码会设置一个“固定不变”的随机地址。
# 如果连接不稳定，可以尝试更换该随机地址。
#
# 更多信息请看文档里的 HID Devices 章节。
#
# ********************************


#********* mouse.txt 的 DEVICES 配置示例 ******
#DEVICE = My Pi   TYPE=Mesh  node=1  ADDRESS = DC:A6:32:04:DB:56
#  PRIMARY_SERVICE = 1800
#    LECHAR=Device Name   SIZE=4   Permit=02 UUID=2A00  
#    LECHAR=Appearance    SIZE=2   Permit=02 UUID=2A01  
#  PRIMARY_SERVICE = 180A
#    LECHAR= PnP ID       SIZE=7 Permit=02 UUID=2A50  
#  PRIMARY_SERVICE = 1812
#    LECHAR=Protocol Mode   SIZE=1  Permit=06  UUID=2A4E  
#    LECHAR=HID Info        SIZE=4  Permit=02  UUID=2A4A  
#    LECHAR=HID Ctl Point   SIZE=8  Permit=04  UUID=2A4C  
#    LECHAR=Report Map      SIZE=52 Permit=02  UUID=2A4B  
#    LECHAR=Report1         SIZE=3  Permit=92  UUID=2A4D  
#        ; Report1 必须包含 Report ID = 1
#        ;   在 Report Map 中对应 0x85, 0x01
#        ; unsigned char uuid[2]={0x2A,0x4D};
#        ; index = find_ctic_index(localnode(),UUID_2,uuid);
#        ; 发送数据：write_ctic(localnode(),index,data,0);
#********/


#**** 鼠标 REPORT MAP（HID 描述符） *****
# 来自下列文档的附录 E.10：
# https://www.usb.org/sites/default/files/documents/hid1_11.pdf
# 这里额外加入了 Report ID = 1（0x85, 0x01）
# 注意：reportmap 的长度（此处为 52）必须在 mouse.txt 里对应配置，例如：
#    LECHAR=Report Map      SIZE=52 Permit=02  UUID=2A4B
reportmap = [0x05,0x01,0x09,0x02,0xA1,0x01,0x85,0x01,0x09,0x01,0xA1,0x00,0x05,0x09,0x19,0x01,\
             0x29,0x03,0x15,0x00,0x25,0x01,0x95,0x03,0x75,0x01,0x81,0x02,0x95,0x01,0x75,0x05,\
             0x81,0x01,0x05,0x01,0x09,0x30,0x09,0x31,0x15,0x81,0x25,0x7F,0x75,0x08,0x95,0x02,\
             0x81,0x06,0xC0,0xC0]

  # 注意：report 的长度（此处为 3）也必须在 mouse.txt 里对应配置，例如：
  #   LECHAR=Report1         SIZE=3  Permit=92  UUID=2A4D
report = [0,0,0]

name = "幻肢"
appear = [0xC2,0x03]  # 03C2 = 在连接设备上显示“鼠标”图标
pnpinfo = [0x02,0x6B,0x1D,0x46,0x02,0x37,0x05]
protocolmode = [0x01]
hidinfo = [0x01,0x11,0x00,0x02]
reportindex = -1
node = 0
xydel = 8   # 光标步进大小（本文件中未使用）
fd = None

def lecallback(clientnode,op,cticn):
  global xydel
  global fd
       
  if(op == btfpy.LE_CONNECT):  # 客户端已连接
    fd = open('/dev/input/mouse0','rb')
    if(fd == None):
      print("Connected OK. Failed to open /dev/input/mouse0. x stops server")
    else: 
      print("Connected OK. Mouse sent to client. x stops server")
      os.set_blocking(fd.fileno(),False)  # 设置为“非阻塞读取”（没有数据时不阻塞）
    
  if(fd != None and op == btfpy.LE_TIMER):   # 定时器事件到（由 Le_server 的周期触发）
    buf = fd.read(3)  # 尝试读取 3 字节鼠标数据
    if(buf != None and len(buf) == 3):  # 读到完整数据
      send_mouse(buf[1],-buf[2],buf[0])  # 发送鼠标数据（此处对 Y 取反）
      # 如果发现 Y 方向相反，可改为：send_mouse(buf[1],buf[2],buf[0])
  if(op == btfpy.LE_DISCONNECT):  # 断开连接
    return(btfpy.SERVER_EXIT)  # 退出服务器
  return(btfpy.SERVER_CONTINUE)

#*********** 发送鼠标报告（HID Report） *****************
# x, y：鼠标相对位移，范围 -127 到 127
#
# but：按键位（bit）
#   1 = 左键
#   2 = 右键
#   4 = 中键
#
# 对于“单击”，通常会先发送按下（例如 but=1），再发送一次 but=0 表示抬起。
#
#********************************/

def send_mouse(x,y,but):
  global reportindex
  global node

  # 把有符号的 x/y（-127..127）转换为 0..255 的单字节表示
  if(x < 0):
    ux = x + 256
  else:
    ux = x
    
  if(y < 0):
    uy = y + 256
  else:
    uy = y
           
  # 写入 Report1（通知/上报给客户端）
  btfpy.Write_ctic(node,reportindex,[but,ux,uy],0)

  return


############ 启动入口 ###########
   
if(btfpy.Init_blue("mouse.txt") == 0):
  exit(0)

if(btfpy.Localnode() != 1):
  print("ERROR - Edit mouse.txt to set ADDRESS = " + btfpy.Device_address(btfpy.Localnode()))
  exit(0)
      
node = btfpy.Localnode()    

# 查找 Report1 的 characteristic 索引
uuid = [0x2A,0x4D]
reportindex = btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid)
if(reportindex < 0):
  print("Failed to find Report characteristic")
  exit(0)

  # 把数据写到本地特征值（node=本机）
uuid = [0x2A,0x00]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),name,0) 

uuid = [0x2A,0x01]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),appear,0) 

uuid = [0x2A,0x4E]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),protocolmode,0)

uuid = [0x2A,0x4A]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),hidinfo,0)

uuid = [0x2A,0x4B]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),reportmap,0)

uuid = [0x2A,0x4D]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),report,0)

uuid = [0x2A,0x50]
btfpy.Write_ctic(node,btfpy.Find_ctic_index(node,btfpy.UUID_2,uuid),pnpinfo,0)
                            
  # 通过硬编码固定值来设置一个“恒定不变”的随机地址。
  # 如果连接时出现 "Attempting Classic connection" 之类错误，换一个地址试试。
  # 如果不调用 set_le_random_address()，系统会在每次运行时生成不同的随机地址。

  # 选择下面 6 个字节：
  # 第一个字节的高 2 位必须为 1
randadd = [0xD3,0x56,0xD6,0x74,0x33,0x05]
btfpy.Set_le_random_address(randadd)
     
  
btfpy.Set_le_wait(20000)  # 允许最多 20 秒完成连接
                                         
btfpy.Le_pair(btfpy.Localnode(),btfpy.JUST_WORKS,0)  # 最简单的配对方式；如果客户端要求
                                                     # 密码（passkey）安全，则移除此命令

btfpy.Set_flags(btfpy.FAST_TIMER,btfpy.FLAG_ON)
btfpy.Le_server(lecallback,20)  # 20ms 快速定时器（触发 LE_TIMER 回调）

if fd != None:  # 如果打开了鼠标设备
  fd.close()  # 关闭设备
    
btfpy.Close_all()
