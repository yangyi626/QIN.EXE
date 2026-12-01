class_name InterludeField
extends FieldInvestigationView
## An optional voyage whose physical staging follows the existing campaign choice.
var station:=0
var outcome:=""

func station_count() -> int:
	return 1

func result_station(_choice: String) -> int:
	return 1

func next_label() -> String:
	return ""

func move_to(_index: int,_snap: bool) -> void:
	pass

func set_outcome(_choice: String,_snap: bool) -> void:
	pass
