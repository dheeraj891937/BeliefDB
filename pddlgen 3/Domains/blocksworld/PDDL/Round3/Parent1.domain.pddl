(define (domain crane-blocksworld-c1)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table)
  (:predicates
    (clear ?b - block)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b)
      (not (heavy ?b))
    )
    :effect (and
      (not (ontable ?b ?t))
      (not (clear ?b)) ; Block is no longer 'clear' when held
      (not (handempty ?c))
      (holding ?c ?b)
    )
  )

  (:action pick-up-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b)
      (heavy ?b)
      (heavy-capable ?c)
    )
    :effect (and
      (not (ontable ?b ?t))
      (not (clear ?b))
      (not (handempty ?c))
      (holding ?c ?b)
    )
  )

  (:action pick-up-from-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (handempty ?c)
      (on ?b1 ?b2)
      (clear ?b1)
      (not (heavy ?b1))
    )
    :effect (and
      (not (on ?b1 ?b2))
      (not (clear ?b1))
      (clear ?b2) ; b2 is now clear
      (not (handempty ?c))
      (holding ?c ?b1)
    )
  )

  (:action pick-up-from-block-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (handempty ?c)
      (on ?b1 ?b2)
      (clear ?b1)
      (heavy ?b1)
      (heavy-capable ?c)
    )
    :effect (and
      (not (on ?b1 ?b2))
      (not (clear ?b1))
      (clear ?b2)
      (not (handempty ?c))
      (holding ?c ?b1)
    )
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and
      (holding ?c ?b)
      (not (table-full ?t))
    )
    :effect (and
      (not (holding ?c ?b))
      (handempty ?c)
      (ontable ?b ?t)
      (clear ?b) ; Block becomes 'clear' when placed
    )
  )

  (:action put-down-on-block
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and
      (holding ?c ?b1)
      (clear ?b2)
    )
    :effect (and
      (not (holding ?c ?b1))
      (handempty ?c)
      (on ?b1 ?b2)
      (not (clear ?b2)) ; b2 is no longer clear
      (clear ?b1) ; b1 is clear
    )
  )
)
