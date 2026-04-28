set table_columns [list check_name status detail]
puts [join [linsert $table_columns 0 "__QD_TABLE_COLUMNS__"] "\t"]

proc _emit_context {category key label value {unit ""}} {
    puts [join [list "__QD_CONTEXT__" $category $key $label $value $unit] "\t"]
}

proc _emit_row {check_name status detail} {
    puts [join [list "__QD_TABLE_ROW__" $check_name $status $detail] "\t"]
}

proc _emit_progress {mode value maximum message} {
    puts [join [list "__QD_PROGRESS__" $mode $value $maximum $message] "\t"]
}

_emit_progress determinate 5 100 "正在检查求解设置..."

set object_count 0
set block_count 0
set fan_count 0
set source_count 0
foreach obj [db_list_objects_recursive] {
    if {[catch {set object_type [$obj getval obtype]}]} {
        continue
    }
    incr object_count
    if {$object_type eq "block"} {
        incr block_count
    }
    if {$object_type eq "fan" || $object_type eq "blower"} {
        incr fan_count
    }
    if {$object_type eq "source" || $object_type eq "resistor"} {
        incr source_count
    }
}

_emit_context solve object_count "Object Count" $object_count "count"
_emit_context solve block_count "Block Count" $block_count "count"
_emit_context solve fan_count "Fan Count" $fan_count "count"
_emit_context solve source_count "Source Count" $source_count "count"

_emit_row "Project objects" [expr {$object_count > 0 ? "ok" : "error"}] [expr {$object_count > 0 ? "Model objects detected" : "No model objects found"}]
_emit_row "Renderable blocks" [expr {$block_count > 0 ? "ok" : "warning"}] [expr {$block_count > 0 ? "Blocks available for solve" : "No block objects found"}]
_emit_row "Thermal sources" [expr {$source_count > 0 ? "ok" : "warning"}] [expr {$source_count > 0 ? "Heat sources detected" : "No source-like objects detected"}]
_emit_row "Flow devices" [expr {$fan_count > 0 ? "ok" : "info"}] [expr {$fan_count > 0 ? "Fan or blower objects detected" : "No fan/blower objects detected"}]

_emit_progress determinate 100 100 "求解设置检查完成"
exit 0