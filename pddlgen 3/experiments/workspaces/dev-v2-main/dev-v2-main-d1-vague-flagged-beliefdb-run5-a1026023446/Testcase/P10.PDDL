(define (problem p10)
  (:domain blocks-complex)

  (:objects
    c1 c2 - crane
    t1 - table
    a b c d e f g h - block
  )

  (:init
    ;; Cranes
    (handempty c1)
    (handempty c2)
    (heavy-capable c2)

    ;; Heavy blocks
    (heavy c)
    (heavy g)

    ;; Left tower
    (on a b)
    (on b c)
    (on c d)
    (ontable d t1)
    (clear a)

    ;; Right tower
    (on e f)
    (on f g)
    (on g h)
    (ontable h t1)
    (clear e)
  )

  (:goal
    (and
      (on c h)
      (on g d)
      (on a e)
      (on b f)
    )
  )
)