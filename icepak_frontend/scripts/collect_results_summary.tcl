set table_columns [list metric value unit]
puts [join [linsert $table_columns 0 "__QD_TABLE_COLUMNS__"] "\t"]

proc _emit_context {category key label value {unit ""}} {
    puts [join [list "__QD_CONTEXT__" $category $key $label $value $unit] "\t"]
}

proc _emit_row {metric value unit} {
    puts [join [list "__QD_TABLE_ROW__" $metric $value $unit] "\t"]
}

proc _emit_progress {mode value maximum message} {
    puts [join [list "__QD_PROGRESS__" $mode $value $maximum $message] "\t"]
}

_emit_progress determinate 5 100 "正在收集结果摘要..."

set object_count 0
set block_count 0
foreach obj [db_list_objects_recursive] {
    if {[catch {set object_type [$obj getval obtype]}]} {
        continue
    }
    incr object_count
    if {$object_type eq "block"} {
        incr block_count
    }
}
_emit_row "Object Count" $object_count "count"
_emit_row "Block Count" $block_count "count"

set metric_pairs {
    {det_aspect Quality Min}
    {skewness Skewness Max}
    {facealign FaceAlignment Min}
    {volume CellVolume Min}
}

_emit_progress determinate 55 100 "正在检查可用网格结果..."
foreach pair $metric_pairs {
    set metric_key [lindex $pair 0]
    set metric_label [lindex $pair 1]
    if {[catch {set metric_value [grid_compute_quality $metric_key 0]} err]} {
        _emit_context results $metric_key $metric_label "unavailable" ""
        continue
    }
    _emit_context results $metric_key $metric_label [format %.6g $metric_value] ""
    _emit_row $metric_label [format %.6g $metric_value] ""
}

_emit_progress determinate 100 100 "结果摘要收集完成"
exit 0