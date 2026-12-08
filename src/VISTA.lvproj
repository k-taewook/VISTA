<?xml version='1.0' encoding='UTF-8'?>
<Project Type="Project" LVVersion="26008000">
	<Property Name="NI.LV.All.SaveVersion" Type="Str">26.0</Property>
	<Property Name="NI.LV.All.SourceOnly" Type="Bool">true</Property>
	<Item Name="My Computer" Type="My Computer">
		<Property Name="server.app.propertiesEnabled" Type="Bool">true</Property>
		<Property Name="server.control.propertiesEnabled" Type="Bool">true</Property>
		<Property Name="server.tcp.enabled" Type="Bool">false</Property>
		<Property Name="server.tcp.port" Type="Int">0</Property>
		<Property Name="server.tcp.serviceName" Type="Str">My Computer/VI Server</Property>
		<Property Name="server.tcp.serviceName.default" Type="Str">My Computer/VI Server</Property>
		<Property Name="server.vi.callsEnabled" Type="Bool">true</Property>
		<Property Name="server.vi.propertiesEnabled" Type="Bool">true</Property>
		<Property Name="specify.custom.address" Type="Bool">false</Property>
		<Item Name="ChState.ctl" Type="VI" URL="../ChState.ctl"/>
		<Item Name="ChStatus.vi" Type="VI" URL="../ChStatus.vi"/>
		<Item Name="Detect.vi" Type="VI" URL="../Detect.vi"/>
		<Item Name="EventState.vi" Type="VI" URL="../EventState.vi"/>
		<Item Name="GenChannel.vi" Type="VI" URL="../GenChannel.vi"/>
		<Item Name="Generator.vi" Type="VI" URL="../Generator.vi"/>
		<Item Name="HistoryViewer.vi" Type="VI" URL="../HistoryViewer.vi"/>
		<Item Name="Main.vi" Type="VI" URL="../Main.vi"/>
		<Item Name="Monitor.vi" Type="VI" URL="../Monitor.vi"/>
		<Item Name="VISTA_Stop.vi" Type="VI" URL="../VISTA_Stop.vi"/>
		<Item Name="Dependencies" Type="Dependencies"/>
		<Item Name="Build Specifications" Type="Build"/>
	</Item>
</Project>
