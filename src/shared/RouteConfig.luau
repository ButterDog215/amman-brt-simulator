--!strict
--[[
	RouteConfig.luau
	Amman BRT Route 99 stop registry (Sweileh Terminal <-> Jordan Museum)
	and sequential map chunk EndSocket anchors.
]]

export type RouteStop = {
	Order: number,
	Id: string,
	NameEn: string,
	NameAr: string,
	IsTerminus: boolean,
	DefaultDwellSeconds: number,
}

export type RouteDefinition = {
	RouteNumber: string,
	NameEn: string,
	NameAr: string,
	BaseFareJod: number,
	Stops: { RouteStop },
}

local Route99Stops: { RouteStop } = {
	table.freeze({
		Order = 1,
		Id = "R99_01_SWEILEH_TERMINAL",
		NameEn = "Sweileh Terminal",
		NameAr = "محطة صويلح",
		IsTerminus = true,
		DefaultDwellSeconds = 25,
	}),
	table.freeze({
		Order = 2,
		Id = "R99_02_UNIVERSITY_OF_JORDAN",
		NameEn = "University of Jordan",
		NameAr = "الجامعة الأردنية",
		IsTerminus = false,
		DefaultDwellSeconds = 18,
	}),
	table.freeze({
		Order = 3,
		Id = "R99_03_UNIVERSITY_HOSPITAL",
		NameEn = "Jordan University Hospital",
		NameAr = "مستشفى الجامعة الأردنية",
		IsTerminus = false,
		DefaultDwellSeconds = 15,
	}),
	table.freeze({
		Order = 4,
		Id = "R99_04_FACULTY_OF_AGRICULTURE",
		NameEn = "Faculty of Agriculture",
		NameAr = "كلية الزراعة",
		IsTerminus = false,
		DefaultDwellSeconds = 14,
	}),
	table.freeze({
		Order = 5,
		Id = "R99_05_AL_SAHAFA",
		NameEn = "Al-Sahafa Tunnel",
		NameAr = "نفق الصحافة",
		IsTerminus = false,
		DefaultDwellSeconds = 14,
	}),
	table.freeze({
		Order = 6,
		Id = "R99_06_SPORTS_CITY",
		NameEn = "Sports City",
		NameAr = "المدينة الرياضية",
		IsTerminus = false,
		DefaultDwellSeconds = 18,
	}),
	table.freeze({
		Order = 7,
		Id = "R99_07_SHMEISANI",
		NameEn = "Shmeisani",
		NameAr = "الشميساني",
		IsTerminus = false,
		DefaultDwellSeconds = 15,
	}),
	table.freeze({
		Order = 8,
		Id = "R99_08_AL_ABDALI",
		NameEn = "Al-Abdali",
		NameAr = "العبدلي",
		IsTerminus = false,
		DefaultDwellSeconds = 18,
	}),
	table.freeze({
		Order = 9,
		Id = "R99_09_DOWNTOWN_AL_HUSSEINI",
		NameEn = "Downtown (Al-Husseini)",
		NameAr = "وسط البلد (الحسيني)",
		IsTerminus = false,
		DefaultDwellSeconds = 16,
	}),
	table.freeze({
		Order = 10,
		Id = "R99_10_JORDAN_MUSEUM",
		NameEn = "Jordan Museum",
		NameAr = "متحف الأردن",
		IsTerminus = true,
		DefaultDwellSeconds = 25,
	}),
}

local RouteConfig = {
	Route99 = table.freeze({
		RouteNumber = "99",
		NameEn = "Sweileh Terminal <-> Jordan Museum",
		NameAr = "محطة صويلح <-> متحف الأردن",
		BaseFareJod = 0.55,
		Stops = table.freeze(Route99Stops),
	}) :: RouteDefinition,

	-- Provisional Chunk 1 EndSocket placeholder (locked during Chunk 1 Pass 1)
	ChunkSockets = table.freeze({
		Chunk1_EndSocket = CFrame.new(-3500, 180, -3500),
	}),
}

function RouteConfig.GetStopByOrder(order: number): RouteStop?
	return RouteConfig.Route99.Stops[order]
end

function RouteConfig.GetStopById(stopId: string): RouteStop?
	for _, stop in ipairs(RouteConfig.Route99.Stops) do
		if stop.Id == stopId then
			return stop
		end
	end
	return nil
end

return table.freeze(RouteConfig)
