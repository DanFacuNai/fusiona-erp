from app.application import FusionaApp

from app.services.installation_service import (
    InstallationService
)

if __name__ == "__main__":

    InstallationService.get_installation_id()

    app = FusionaApp()

    app.mainloop()