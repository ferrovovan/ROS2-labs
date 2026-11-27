"""Structural tests for the generated URDF of course_ackermann."""
import pathlib
import subprocess
import xml.etree.ElementTree as ET

import pytest

XACRO = pathlib.Path(__file__).resolve().parents[1] / 'urdf' / 'vehicle.urdf.xacro'


@pytest.fixture(scope='module')
def urdf_root():
    """Expand the xacro once and parse the resulting URDF."""
    out = subprocess.run(['xacro', str(XACRO)],
                         capture_output=True, text=True, check=True)
    return ET.fromstring(out.stdout)


def joint_map(root):
    """Return {child_link: (parent_link, joint_type)}."""
    return {j.find('child').get('link'):
            (j.find('parent').get('link'), j.get('type'))
            for j in root.findall('joint')}


def test_tree_is_connected_and_acyclic(urdf_root):
    """Every non-root link has exactly one parent; root is base_link."""
    parents = joint_map(urdf_root)
    links = {l.get('name') for l in urdf_root.findall('link')}
    assert 'base_link' in links and 'base_link' not in parents
    for link in links - {'base_link'}:
        assert link in parents, link
    for child, (parent, _t) in parents.items():
        assert parent in links and parent != child
    walking = set(parents.keys())
    for child in list(walking):
        seen = set()
        node = child
        while node in parents:
            assert node not in seen, 'cycle at %s' % child
            seen.add(node)
            node = parents[node][0]
        assert node == 'base_link'


def test_sensor_parents_and_fixed_type(urdf_root):
    """Sensors are fixed children of base_link (correct before the defect)."""
    parents = joint_map(urdf_root)
    for sensor in ('camera_link', 'lidar_link', 'imu_link'):
        assert parents[sensor] == ('base_link', 'fixed')


def test_expected_transform_lidar(urdf_root):
    """base_link -> lidar_link origin matches the SDF platform offset."""
    for joint in urdf_root.findall('joint'):
        if joint.find('child').get('link') == 'lidar_link':
            xyz = joint.find('origin').get('xyz').split()
            assert [float(v) for v in xyz] == [0.28, 0.0, 0.38]
            return
    pytest.fail('lidar joint not found')


def test_metric_sizes_are_plausible(urdf_root):
    """Key dimensions from the SDF in SI units."""
    sizes = {}
    for link in urdf_root.findall('link'):
        for geom in link.iter('box'):
            sizes[link.get('name')] = [
                float(v) for v in geom.get('size').split()]
            break
    assert sizes['base_link'] == pytest.approx([1.05, 0.52, 0.22])
    radii = [float(c.get('radius'))
             for link in urdf_root.findall('link')
             for c in link.iter('cylinder')][:1]
    assert radii == pytest.approx([0.12])


def test_inertia_is_physical(urdf_root):
    """Positive mass, triangle inequality, positive diagonals."""
    for link in urdf_root.findall('link'):
        inertia = link.find('inertial')
        assert inertia is not None, link.get('name')
        mass = float(inertia.find('mass').get('value'))
        assert mass > 0.0
        i = inertia.find('inertia')
        ixx, iyy, izz = (float(i.get(k)) for k in ('ixx', 'iyy', 'izz'))
        assert ixx > 0 and iyy > 0 and izz > 0
        assert ixx + iyy >= izz - 1e-12
        assert ixx + izz >= iyy - 1e-12
        assert iyy + izz >= ixx - 1e-12
