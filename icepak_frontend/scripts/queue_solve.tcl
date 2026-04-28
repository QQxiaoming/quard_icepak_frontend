set table_columns [list step status detail]
puts [join [linsert $table_columns 0 "__QD_TABLE_COLUMNS__"] "\t"]

proc _emit_context {category key label value {unit ""}} {
    puts [join [list "__QD_CONTEXT__" $category $key $label $value $unit] "\t"]
}

proc _emit_row {step status detail} {
    puts [join [list "__QD_TABLE_ROW__" $step $status $detail] "\t"]
}

proc _emit_progress {mode value maximum message} {
    puts [join [list "__QD_PROGRESS__" $mode $value $maximum $message] "\t"]
}

_emit_progress determinate 5 100 "正在准备求解任务..."
set save_status "skipped"
if {[llength [info commands auto_save_all]] > 0} {
    if {[catch {auto_save_all} err]} {
        _emit_row "Save project" "warning" $err
    } else {
        set save_status "ok"
        _emit_row "Save project" "ok" "Project saved before solve"
    }
} elseif {[llength [info commands icepak_save]] > 0} {
    if {[catch {icepak_save 0} err]} {
        _emit_row "Save project" "warning" $err
    } else {
        set save_status "ok"
        _emit_row "Save project" "ok" "Project saved with icepak_save"
    }
}

_emit_progress determinate 35 100 "正在提交求解命令..."
set solve_started 0
set solve_command ""
set solve_error ""
foreach candidate {solve_problem solve} {
    if {[llength [info commands $candidate]] <= 0} {
        continue
    }
    if {[catch {$candidate} err]} {
        set solve_error $err
        continue
    }
    set solve_started 1
    set solve_command $candidate
    break
}

if {!$solve_started} {
    _emit_context solve status "Solve Status" "failed" ""
    _emit_context solve command "Solve Command" "unavailable" ""
    _emit_row "Queue solve" "error" [expr {$solve_error ne "" ? $solve_error : "No supported solve command found in current Icepak runtime"}]
    error [expr {$solve_error ne "" ? $solve_error : "No supported solve command found in current Icepak runtime"}]
}

_emit_context solve status "Solve Status" "queued" ""
_emit_context solve command "Solve Command" $solve_command ""
_emit_context solve save_status "Save Status" $save_status ""
_emit_row "Queue solve" "ok" [format "Solve launched with command %s" $solve_command]
_emit_progress determinate 100 100 "求解命令已提交"
exit 0