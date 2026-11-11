"""Direct stiffness method for a TrussModel: displacement, member forces, reactions
    
    Sign Convention :  x right & y up positive member force
"""

import numpy as np

def number_of_dofs(model):
    """Right now only pin joint considered"""
    return 2 * len(model.nodes)

def node_dof_indices(model, name):
    """The two DOF numbers (labels) that belong to one node.

    Every node can move in x and in y, so it gets two DOF numbers. The node
    at position i in `model.nodes` (in the order the nodes were added, counting
    from 0) gets 2*i for its x movement and 2*i + 1 for its y movement.
    Supported nodes are numbered too; their blocked DOFs are removed later.

    In simple words it gives you basically node token.

    Example (nodes added as A, B, C):
        A -> (0, 1),  B -> (2, 3),  C -> (4, 5)

    Args:
        model: the TrussModel.
        name: name of the node, e.g. "C".

    Returns:
        (x_dof, y_dof): the DOF number of the node's x movement and of its
        y movement. These are labels (positions in K, F and u), not counts.

    Raises:
        ValueError: if there is no node with this name.
    """
    model.get_node(name)
    for i, node in enumerate(model.nodes):
        if name == node:
            index = i

    return (2*index, 2*index +1)

def member_stiffness(model, member_index):
    """Stiffness matrix (4x4) of one member in global x/y coordinates.

    The member acts as a spring along its axis with stiffness EA/L. The
    matrix links the four end movements of the member to the four end forces:
    f = k · u. Rows and columns are in the order

        0: start x,  1: start y,  2: end x,  3: end y

    Column j holds the forces at the four DOFs when only movement j is 1 and
    the others are 0. With c = cos and s = sin of the member's direction:

        k = EA/L · [[ c²,  cs, -c², -cs],
                    [ cs,  s², -cs, -s²],
                    [-c², -cs,  c²,  cs],
                    [-cs, -s²,  cs,  s²]]

    Args:
        model: the TrussModel.
        member_index: index of the member in `model.members`.

    Returns:
        The 4x4 stiffness matrix as a NumPy array (N/m). 
    """
    E = model.members[member_index]["E"]
    A = model.members[member_index]["A"]
    L = model.get_member_length(member_index)

    coefficient = E*A / L
    cos, sin = model.member_direction(member_index)

    array_element = np.array([[cos**2, cos*sin],[cos*sin, sin**2]])
    stiffness_matrix = coefficient * np.block([[array_element, -array_element],[-array_element, array_element]])

    return stiffness_matrix

def assemble_stiffness(model):
    """Global stiffness matrix K of the whole truss.

    K links the displacements of all nodes to the forces at all nodes:
    F = K · u. It has one row and one column per DOF, in the order of
    node_dof_indices (A x, A y, B x, B y, ...). It is built by adding the 4x4 matrix
    of every member (member_stiffness) into K at the DOFs of the member's
    start and end node. Values from members that share a node are added up.

    K alone cannot be solved yet: without supports the truss could move as a
    whole. The DOFs blocked by supports are removed in a later step.

    Args:
        model: the TrussModel.

    Returns:
        K as an n x n NumPy array (N/m), with n = number_of_dofs(model).
        It is symmetric and every row sums to 0.
    """
    n = number_of_dofs(model)
    K = np.zeros((n,n), dtype=float)

    for index, member in enumerate(model.members):

        # Finding the start and end node name
        start_node_name = member["start_name"]
        end_node_name = member["end_name"]

        # getting the DOF for start and end node
        start_node_dof = node_dof_indices(model, start_node_name)
        end_node_dof = node_dof_indices(model, end_node_name)

        nodes_dof = [start_node_dof, end_node_dof]
        
        nodes_dof = np.array(nodes_dof).flatten()

        # Calculating member stiffness k
        k = member_stiffness(model, index)

        for i, row in enumerate(nodes_dof):
            for j, col in enumerate(nodes_dof):

                K[row,col] += k[i,j] 


    return K

def assemble_load(model):
    """Global load vector F of the whole truss.

    F holds the external load at every DOF, in the same order as K
    (A x, A y, B x, B y, ...). Each load is placed at the two DOFs of its
    node: Fx at the node's x DOF, Fy at its y DOF. DOFs without a load stay 0.

    Sign convention: Fx positive to the right, Fy positive upwards, so a
    downward load has a negative Fy.

    Example (nodes added as A, B, C; Fy = -10000 at C):
        F = [0, 0, 0, 0, 0, -10000]

    Args:
        model: the TrussModel.

    Returns:
        F as a NumPy array of length n (N), with n = number_of_dofs(model).
    """
    size = number_of_dofs(model)
    F = np.zeros(size)

    for name, force in model.loads.items():
        x_dof_token, y_dof_token = node_dof_indices(model, name)
        F[x_dof_token] += force["Fx"]
        F[y_dof_token] += force["Fy"]


    return F

def free_dofs(model):
    """The DOF numbers of all movements that are not blocked by a support.

    A node without a support can move in x and y, so both of its DOFs are
    free. At a supported node, only the directions that are not fixed are
    free: a pin blocks x and y (no free DOF), a roller blocks only y (x stays
    free). The free DOFs are the unknown displacements the solver calculates;
    the blocked ones are known to be 0.

    Example (nodes added as A, B, C; pin at A, roller at B):
        A -> blocked, B x -> 2, C -> 4 and 5, so the result is [2, 4, 5]

    Args:
        model: the TrussModel.

    Returns:
        List of the free DOF numbers in ascending order (the order the nodes
        were added).
    """
    free_node_tokens = []

    for name in model.nodes:
        x_dof_token, y_dof_token = node_dof_indices(model, name)

        # Checking if the node is supported or not

        if name in model.supports:
            if not model.supports[name]["fix_x"]:
                free_node_tokens.append(x_dof_token)

            if not model.supports[name]["fix_y"]:
                free_node_tokens.append(y_dof_token)

        else:
            free_node_tokens.append(x_dof_token)
            free_node_tokens.append(y_dof_token)

    return free_node_tokens

def solve_displacement(model):
    """Displacements of all nodes under the loads (K · u = F).

    K and F are cut down to the free DOFs (free_dofs), because only there the
    movement is unknown and the force is known. This smaller system is solved,
    and the result is put back into a full u. The DOFs blocked by supports
    stay 0.

    Example (triangle A(0,0), B(4,0), C(4,3), all bars E = A = 1;
    pin at A, roller at B; Fy = -12 at C):
        u = [0, 0, 0, 0, 27, -36]  (C moves 27 right and 36 down)

    Args:
        model: the TrussModel.

    Returns:
        u as a NumPy array of length n (m), with n = number_of_dofs(model),
        in the same order as K and F (A x, A y, B x, B y, ...). Use
        node_dof_indices to find the movement of one node.

    Raises:
        numpy.linalg.LinAlgError: if the truss is unstable (it can move
            without stretching any member, e.g. too few supports or members).
    """
    u = np.zeros(number_of_dofs(model)) # displacement

    K = assemble_stiffness(model)   # Stiffness matrix of the whole truss system
    F = assemble_load(model) # Load acting on each nodes
    free_tokens = free_dofs(model)

    F_free = F[free_tokens]
    K_free = K[np.ix_(free_tokens, free_tokens)]

    # Solving the linear algebra (K * u = F)
    u_free = np.linalg.solve(K_free, F_free)

    u[free_tokens] = u_free

    return u


def member_forces(model, u):
    """Normal force N in every member, from the node displacements.

    Only the movement along the member changes its length. The elongation is
    the relative movement (end minus start) projected onto the member's
    direction: elongation = cos · relative x + sin · relative y. Then
    N = EA/L · elongation (Hooke's law).

    Sign convention: N positive = tension (the member gets longer),
    N negative = compression (it gets shorter). Swapping the start and end
    node of a member does not change N.

    Example (triangle A(0,0), B(4,0), C(4,3), members A-B, B-C, A-C, all
    E = A = 1; pin at A, roller at B; Fy = -12 at C, u from
    solve_displacement):
        N = [0, -12, 0]  (only B-C carries the load, in compression)

    Args:
        model: the TrussModel.
        u: displacements of all nodes, as returned by solve_displacement.

    Returns:
        N as a NumPy array (N), one value per member, in the order of
        `model.members` (position i is member i).
    """
    forces = []
    for index, member in enumerate(model.members):

        start_name = member["start_name"]
        end_name = member["end_name"]
        E = member["E"]
        A = member["A"]
        L = model.get_member_length(index)

        # Getting the start and end tokens of a member
        start_x_dof, start_y_dof = node_dof_indices(model, start_name)
        end_x_dof, end_y_dof = node_dof_indices(model, end_name)

        # Reading the movements from u at these tokens: start x, start y, end x and end y
        start_x = u[start_x_dof]
        start_y = u[start_y_dof]

        end_x = u[end_x_dof]
        end_y = u[end_y_dof]

        # Calculating the relative movements
        relative_x = end_x - start_x
        relative_y = end_y - start_y

        # Calculating the direction of a member
        cos, sin = model.member_direction(index)

        # Calculating its elongation along the bar
        elongation = cos * relative_x + sin * relative_y

        N = (E*A / L) * elongation
        forces.append(N)

    return np.array(forces)

def reactions(model, u):
    """Support reactions: the forces with which the supports hold the truss.

    K · u is the total outside force needed at every DOF to hold the truss in
    its deformed shape u, i.e. the applied load plus the support reaction
    (K · u = F + R). Subtracting the loads leaves the reactions: R = K · u - F.
    At free DOFs this is 0; at blocked DOFs it is the reaction. A roller gets
    Rx = 0 automatically, since its x DOF is free.

    Sign convention: Rx positive to the right, Ry positive upwards. Together
    with the loads, the reactions are in equilibrium (they sum to 0 in x and y).

    Example (triangle A(0,0), B(4,0), C(4,3), pin at A, roller at B;
    Fy = -12 at C):
        {"A": {"Rx": 0, "Ry": 0}, "B": {"Rx": 0, "Ry": 12}}

    Args:
        model: the TrussModel.
        u: displacements of all nodes, as returned by solve_displacement.

    Returns:
        Dictionary {name: {"Rx": Rx, "Ry": Ry}} (N), one entry per
        supported node, in the order the supports were added.
    """
    K = assemble_stiffness(model)
    F = assemble_load(model)

    # Total outside force at every DOF minus the applied loads
    R = K @ u - F

    support_reactions = {}
    for name in model.supports:
        x_dof_token, y_dof_token = node_dof_indices(model, name)

        support_reactions[name] = {
            "Rx": R[x_dof_token],
            "Ry": R[y_dof_token]
            }

    return support_reactions

def solve(model):
    """Solve the truss: displacements, member forces and reactions in one go.

    Runs solve_displacement once and uses its u for member_forces and
    reactions, so the truss is only solved one time.

    Args:
        model: the TrussModel.

    Returns:
        Dictionary with the results:
            "u": displacements of all nodes (see solve_displacement),
            "N": normal force in every member (see member_forces),
            "reactions": support reactions per node (see reactions).

    Raises:
        numpy.linalg.LinAlgError: if the truss is unstable.
    """
    u = solve_displacement(model)

    return {
        "u": u, # how far each node move
        "N": member_forces(model, u), # force acting on members
        "reactions": reactions(model, u) # support reaction forces
        }
