"""Character definitions and procedural character portraits."""
from dataclasses import dataclass
import math
import pygame
from game.config import CYAN, PINK


@dataclass(frozen=True)
class FighterSpec:
    name: str
    description: str
    accent: tuple[int, int, int]
    health: int = 100
    mobility: str = "Balanced"
    speed_scale: float = 1.0
    light_speed: float = 1.0
    heavy_scale: float = 1.0
    impact_scale: float = 1.0
    recovery_scale: float = 1.0


FIGHTERS = (
    FighterSpec("NEON", "A cybernetic striker with fast light attacks and cyan energy.", CYAN,
                mobility="Agile", speed_scale=1.04, light_speed=.9, heavy_scale=.95),
    FighterSpec("VORTEX", "An augmented brawler with powerful kicks and magenta energy.", PINK,
                mobility="Steady", speed_scale=.96, heavy_scale=1.05, impact_scale=1.15,
                recovery_scale=1.08),
)


def draw_portrait(surface, center, spec, scale=1.0, time=0.0):
    """Draw an original angular suit illustration in local coordinates."""
    art = pygame.Surface((240, 300), pygame.SRCALPHA)
    accent = spec.accent
    armor = (36, 47, 71)
    edge = (83, 105, 132)
    dark = (15, 22, 39)
    heavy = spec.name == "VORTEX"
    bob = int(math.sin(time * 2) * 2)

    def poly(points, color, outline=None):
        pts = [(x, y + bob) for x, y in points]
        pygame.draw.polygon(art, color, pts)
        if outline:
            pygame.draw.lines(art, outline, True, pts, 2)

    # Layer legs, torso, arms and helmet from back to front.
    poly([(81,175),(115,173),(112,223),(91,273),(57,273),(68,249)], armor, edge)
    poly([(123,174),(153,174),(165,224),(180,270),(145,274),(125,233)], armor, edge)
    poly([(66,242),(93,247),(90,273),(100,283),(53,283)], dark, edge)
    poly([(144,245),(167,240),(181,269),(195,282),(146,282)], dark, edge)
    poly([(75,110),(103,95),(140,98),(163,119),(148,169),(152,185),(86,187),(78,155)], armor, edge)
    poly([(80,119),(105,108),(120,123),(139,107),(158,120),(145,143),(120,151),(91,142)], dark, edge)
    poly([(95,119),(111,124),(119,137),(128,124),(146,117),(139,134),(120,144),(101,135)], accent)
    poly([(86,168),(148,165),(151,179),(85,182)], dark, accent)
    width = 8 if heavy else 0
    poly([(74,111),(91,122),(78,156),(62,169),(48,155),(55-width,124)], armor, edge)
    poly([(48,151),(67,158),(64,190),(49,206),(36,193)], dark, edge)
    poly([(155,112),(174+width,119),(187,151),(171,164),(153,145)], armor, edge)
    poly([(170,151),(188,148),(199,180),(187,198),(172,187)], dark, edge)
    poly([(40,166),(57,171),(55,181),(39,177)], accent)
    poly([(176,165),(190,160),(194,172),(179,177)], accent)
    poly([(95,84),(92,59),(105,39),(133,34),(151,51),(152,79),(137,101),(110,101)], armor, edge)
    poly([(96,59),(106,44),(133,39),(146,51),(123,50),(108,64)], edge)
    poly([(96,64),(111,61),(148,58),(150,70),(130,79),(101,77)], dark)
    poly([(99,67),(145,63),(139,70),(104,73)], accent)
    poly([(105,81),(133,83),(143,77),(134,94),(113,95)], dark, edge)
    if heavy:
        poly([(49,119),(65,107),(88,113),(79,132),(56,139),(43,130)], edge, dark)
        poly([(153,110),(173,107),(190,124),(183,140),(162,133)], edge, dark)
        poly([(49,123),(72,116),(66,124),(47,132)], accent)
        poly([(161,116),(173,115),(185,126),(166,123)], accent)
    poly([(73,121),(82,119),(73,139),(64,142)], accent)
    poly([(87,201),(97,198),(91,224),(79,235)], accent)
    poly([(139,198),(150,201),(159,229),(150,223)], accent)
    size = (int(240 * scale), int(300 * scale))
    art = pygame.transform.smoothscale(art, size)
    surface.blit(art, art.get_rect(center=center))
