"""Only add local navigation. Keep device identity, feature flags and service IPC intact."""
BUTTON = r'''i.tW&&!i.M9&&le.some(x=>x.type===_.d3.SMART_CONNECT_KEY)&&(0,g.jsxs)("button",{
 type:"button",id:"mi14-services",className:"sortListItemContainer allparty"+(localServices?" active":""),
 "aria-pressed":localServices,style:{border:0,padding:0,font:"inherit",color:"inherit",flexShrink:0},
 onClick:()=>{const entry=le.find(x=>x.type===_.d3.SMART_CONNECT_KEY);ir(entry.type,entry.navigate,"none");if(entry.navigate!==false)Kn("mi14-services")},
 children:[(0,g.jsx)("svg",{className:"styledNavigatorItem",viewBox:"0 0 24 24",fill:"none","aria-hidden":true,
 children:(0,g.jsxs)("g",{children:[(0,g.jsx)("rect",{width:24,height:24,rx:7,fill:"#4079EC"}),
 (0,g.jsx)("path",{d:"M5 8h3m4 0h7M5 16h7m4 0h3M12 8a2 2 0 1 1-4 0 2 2 0 1 1 4 0M16 16a2 2 0 1 1-4 0 2 2 0 1 1 4 0",stroke:"white",strokeWidth:1.55,strokeLinecap:"round"})]})}),
 (0,g.jsx)("div",{className:"appName app_name_text",style:ue?{}:{color:"#4C4C4C"},children:"服务管理"})]})'''
def add_service(js,once):
    nav='Vn=Gn[0],Kn=Gn[1]'
    js=once(js,nav,nav+',localServices=i.tW&&!i.M9&&Vn==="mi14-services"&&T===_.d3.SMART_CONNECT_KEY')
    anchor='lastConnectedNodeId:Bn.current,isDarkMode:ue})]})}))})]}),(0,g.jsxs)("div",{className:"settingListContainer"'
    js=once(js,anchor,anchor.replace('})]}),(0,g.jsxs)', '}) ,'+BUTTON+']}),(0,g.jsxs)'))
    js=once(js,'e.type===T&&"none"===R?"active":""," allparty "', '!localServices&&e.type===T&&"none"===R?"active":""," allparty "')
    js=once(js,'case _.d3.SMART_CONNECT_KEY:return t===T&&"none"===R?', 'case _.d3.SMART_CONNECT_KEY:return !localServices&&t===T&&"none"===R?')
    js=once(js,'ir=function e(t){var n,r,o,s=!(arguments.length>1', 'ir=function e(t){if(Vn==="mi14-services")Kn(1);var n,r,o,s=!(arguments.length>1')
    # Vn already travels through the original consent and login wrappers as pageType.
    i=js.rindex('currentLanguage=window.getArgv.getLangue(),MainScreen=function e(t)',0,js.index('IDS_SERVICE_MANAGEMENT'))
    j=js.index('IDS_SERVICE_MANAGEMENT',i)
    section=once(js[i:j],'D=f[0],T=f[1]', 'D=NOHONOR$1&&!IS_MAC_VERSION$1&&t?.pageType==="mi14-services"?1:f[0],T=f[1]')
    return js[:i]+section+js[j:]
