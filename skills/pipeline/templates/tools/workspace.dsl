workspace "System" "C4 model" {
  model {
    user = person "User"
    system = softwareSystem "System" {
      api = container "API" "Handles requests" "FastAPI"
      db = container "Database" "Stores data" "PostgreSQL"
    }
    user -> api "Uses" "HTTPS"
    api -> db "Reads and writes" "SQL"
  }
  views {
    systemContext system {
      include *
      autolayout lr
    }
    container system {
      include *
      autolayout lr
    }
    theme default
  }
}
