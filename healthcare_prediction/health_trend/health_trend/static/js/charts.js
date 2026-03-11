// Disease Trend Analytics - Chart.js Configuration

// Global Chart.js defaults
Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";
Chart.defaults.font.size = 12;
Chart.defaults.color = '#666';
Chart.defaults.borderColor = '#ddd';

// Custom color palette
const primaryColors = [
  '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
  '#9966FF', '#FF9940', '#FF6B6B', '#4ECDC4',
  '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F'
];

// Helper function for chart configuration
function getChartConfig(type, labels, data, label, backgroundColor) {
  return {
    type: type,
    data: {
      labels: labels,
      datasets: [{
        label: label || 'Data',
        data: data,
        backgroundColor: backgroundColor || primaryColors[0],
        borderColor: '#ddd',
        borderWidth: 1
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: true,
          position: 'top'
        }
      }
    }
  };
}

// Helper to create gradient
function createGradient(ctx, color1, color2) {
  const gradient = ctx.createLinearGradient(0, 0, 0, 300);
  gradient.addColorStop(0, color1);
  gradient.addColorStop(1, color2);
  return gradient;
}

// =====================================================================
// Auto-refresh dashboard every 10 seconds
// =====================================================================
function startAutoRefresh(url) {
  setInterval(function() {
    $.get(url, function(data) {
      // Replace main container content
      $('.container').html($(data).find('.container').html());
    });
  }, 10000);
}

// =====================================================================
// Notification center AJAX handlers
// =====================================================================
$(document).on('click', '.mark-read', function(e) {
  e.preventDefault();
  const noteId = $(this).data('id');
  $.post('/alerts/mark_read/', { id: noteId, csrfmiddlewaretoken: $('input[name=csrfmiddlewaretoken]').val() }, function() {
    location.reload();
  });
});

$(document).on('click', '.acknowledge', function(e) {
  e.preventDefault();
  const noteId = $(this).data('id');
  $.post('/alerts/acknowledge/', { id: noteId, csrfmiddlewaretoken: $('input[name=csrfmiddlewaretoken]').val() }, function() {
    location.reload();
  });
});
