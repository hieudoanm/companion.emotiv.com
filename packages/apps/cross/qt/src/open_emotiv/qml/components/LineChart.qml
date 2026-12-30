import QtQuick

Canvas {
    id: chart
    property var attentionData: []
    property var flowData: []

    onAttentionDataChanged: requestPaint()
    onFlowDataChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    function drawLine(ctx, values, color) {
        if (!values || values.length < 2)
            return
        ctx.strokeStyle = color
        ctx.lineWidth = 2
        ctx.beginPath()
        for (var i = 0; i < values.length; i++) {
            var x = i / (values.length - 1) * width
            var y = height - (Math.max(0, Math.min(100, values[i])) / 100) * height
            if (i === 0) ctx.moveTo(x, y)
            else ctx.lineTo(x, y)
        }
        ctx.stroke()
    }

    Connections {
        target: theme
        function onChanged() { requestPaint() }
    }

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        ctx.clearRect(0, 0, width, height)
        ctx.strokeStyle = theme.chartLine
        ctx.lineWidth = 1
        for (var y = 0; y <= 4; y++) {
            ctx.beginPath()
            ctx.moveTo(0, y * height / 4)
            ctx.lineTo(width, y * height / 4)
            ctx.stroke()
        }
        drawLine(ctx, flowData, theme.violet)
        drawLine(ctx, attentionData, theme.cyan)
    }
}
